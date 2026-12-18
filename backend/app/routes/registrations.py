import os
import secrets
import smtplib
from email.message import EmailMessage

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from pymongo import DESCENDING

from ..extensions import get_db
from ..models import (
    COL_ATTENDANCE,
    COL_DEPARTMENTS,
    COL_EVENTS,
    COL_REGISTRATIONS,
    COL_TEAM_MEMBERS,
    COL_TEAMS,
    COL_USERS,
    id_map,
    next_seq,
    serialize_registration,
    serialize_team,
    utcnow,
)
from ..utils import (
    current_db_user,
    generate_qr_base64,
    notify_user,
    record_audit,
)

registrations_bp = Blueprint("registrations", __name__, url_prefix="/api")


def _send_confirmation_email(to_email: str, subject: str, body: str) -> bool:
    host = os.getenv("SMTP_HOST", "").strip()
    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASSWORD", "").strip()
    if not host or not user or not password:
        return False
    try:
        port = int(os.getenv("SMTP_PORT", "587"))
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = user
        msg["To"] = to_email
        msg.set_content(body)
        with smtplib.SMTP(host, port, timeout=5) as server:
            server.starttls()
            server.login(user, password)
            server.send_message(msg)
        return True
    except Exception:
        return False


@registrations_bp.post("/registrations")
@jwt_required()
def register_for_event():
    db = get_db()
    user = current_db_user()
    data = request.get_json(silent=True) or {}
    event_id = data.get("event_id")
    if not event_id:
        return jsonify({"error": "event_id is required."}), 400

    ev = db[COL_EVENTS].find_one({"id": int(event_id)})
    if not ev:
        return jsonify({"error": "Event not found."}), 404
    if ev["status"] not in ("published", "registration_open"):
        return jsonify({"error": "Registrations are not currently open for this event."}), 400

    existing = db[COL_REGISTRATIONS].find_one({"event_id": ev["id"], "user_id": user["id"], "status": "confirmed"})
    if existing:
        return jsonify({"error": "You are already registered for this event."}), 409

    confirmed_regs = list(db[COL_REGISTRATIONS].find({"event_id": ev["id"], "status": "confirmed"}))
    booked_seats = sum(r.get("participant_count") or 1 for r in confirmed_regs)

    team_obj = None
    if ev["participation_type"] == "team":
        team_name = (data.get("team_name") or "").strip()
        members_input = data.get("members") or []
        if not team_name:
            return jsonify({"error": "Team name is required for team events."}), 400

        raw_count = data.get("participant_count")
        if raw_count is not None and raw_count != "":
            try:
                participant_count = int(raw_count)
            except (TypeError, ValueError):
                return jsonify({"error": "Team participant count must be a valid number."}), 400
        else:
            participant_count = 1 + len(members_input)

        if participant_count < ev["team_min_size"] or participant_count > ev["team_max_size"]:
            return jsonify(
                {
                    "error": f"Team size must be between {ev['team_min_size']} and {ev['team_max_size']} participants (including leader)."
                }
            ), 400
        if 1 + len(members_input) > participant_count:
            return jsonify(
                {
                    "error": f"Listed members ({1 + len(members_input)}) exceed selected team size ({participant_count})."
                }
            ), 400
    else:
        raw_count = data.get("participant_count")
        if raw_count is None or raw_count == "":
            return jsonify({"error": "Please enter the number of participants (1–5) before confirming registration."}), 400
        try:
            participant_count = int(raw_count)
        except (TypeError, ValueError):
            return jsonify({"error": "Participant count must be a valid number."}), 400
        if participant_count < 1 or participant_count > 5:
            return jsonify({"error": "Participant count must be between 1 and 5."}), 400

    if booked_seats + participant_count > ev["capacity"]:
        remaining = max(0, ev["capacity"] - booked_seats)
        return jsonify({"error": f"Only {remaining} seat(s) remaining for this event."}), 400

    if ev["participation_type"] == "team":
        for m in data.get("members") or []:
            if not (m.get("member_name") or "").strip() or not (m.get("member_email") or "").strip():
                return jsonify({"error": "Each team member must include a name and email."}), 400

        team_obj = {
            "id": next_seq(COL_TEAMS, db),
            "event_id": ev["id"],
            "name": (data.get("team_name") or "").strip(),
            "leader_id": user["id"],
            "team_code": f"TEAM-{secrets.token_hex(3).upper()}",
            "created_at": utcnow(),
        }
        db[COL_TEAMS].insert_one(team_obj)
        members_to_insert = [
            {
                "id": next_seq(COL_TEAM_MEMBERS, db),
                "team_id": team_obj["id"],
                "user_id": user["id"],
                "member_name": user["full_name"],
                "member_email": user["email"],
                "student_id": user.get("student_id", ""),
                "role_in_team": "Leader",
            }
        ]
        for m in data.get("members") or []:
            m_name = (m.get("member_name") or "").strip()
            m_email = (m.get("member_email") or "").strip().lower()
            matched_user = db[COL_USERS].find_one({"email": m_email})
            members_to_insert.append(
                {
                    "id": next_seq(COL_TEAM_MEMBERS, db),
                    "team_id": team_obj["id"],
                    "user_id": matched_user["id"] if matched_user else None,
                    "member_name": m_name,
                    "member_email": m_email,
                    "student_id": (m.get("student_id") or "").strip(),
                    "role_in_team": "Member",
                }
            )
        db[COL_TEAM_MEMBERS].insert_many(members_to_insert)

    notify_email = (data.get("confirmation_email") or user["email"]).strip().lower()

    cancelled_reg = db[COL_REGISTRATIONS].find_one({"event_id": ev["id"], "user_id": user["id"], "status": "cancelled"})
    if cancelled_reg:
        updates = {
            "status": "confirmed",
            "team_id": team_obj["id"] if team_obj else None,
            "participant_count": participant_count,
            "notes": (data.get("notes") or "").strip(),
        }
        db[COL_REGISTRATIONS].update_one({"id": cancelled_reg["id"]}, {"$set": updates})
        cancelled_reg.update(updates)
        reg = cancelled_reg
    else:
        reg_code = f"VVITU-REG-{secrets.token_hex(3).upper()}"
        qr_payload = f"VVITU|REG|{reg_code}|EVENT:{ev['id']}|USER:{user['id']}"
        reg = {
            "id": next_seq(COL_REGISTRATIONS, db),
            "registration_code": reg_code,
            "event_id": ev["id"],
            "user_id": user["id"],
            "team_id": team_obj["id"] if team_obj else None,
            "qr_payload": qr_payload,
            "qr_image_base64": generate_qr_base64(qr_payload),
            "participant_count": participant_count,
            "status": "confirmed",
            "notes": (data.get("notes") or "").strip(),
            "registered_at": utcnow(),
        }
        db[COL_REGISTRATIONS].insert_one(reg)

    confirm_msg = (
        f"Confirmed {participant_count} participant(s) for '{ev['title']}' on {ev['event_date']} at {ev['venue']}. "
        f"Registration ID: {reg['registration_code']}. Free entry — no registration fee required."
    )
    notify_user(
        user["id"],
        f"Registration Confirmed: {ev['title']}",
        confirm_msg,
        category="registration",
        link="/my-registrations",
    )
    email_sent = _send_confirmation_email(
        notify_email,
        f"VVITU EventHub Confirmation: {ev['title']} ({reg['registration_code']})",
        confirm_msg,
    )
    record_audit(
        user["id"],
        "EVENT_REGISTER",
        "registration",
        reg["id"],
        f"Registered {participant_count} participant(s) for event {ev['id']}",
    )
    payload = serialize_registration(reg, mdb=db)
    payload["confirmation_message"] = (
        f"Confirmation notification delivered to your VVITU EventHub inbox and queued for {notify_email}."
        if not email_sent
        else f"Confirmation email sent to {notify_email} and saved to your Notifications."
    )
    return jsonify(payload), 201


@registrations_bp.get("/registrations/my")
@jwt_required()
def my_registrations():
    db = get_db()
    user = current_db_user()
    regs = list(db[COL_REGISTRATIONS].find({"user_id": user["id"]}).sort("registered_at", DESCENDING))
    ev_map = id_map(COL_EVENTS, db)
    user_map = {user["id"]: user}
    dept_map = id_map(COL_DEPARTMENTS, db)
    team_map = id_map(COL_TEAMS, db)
    att_by_reg = {a["registration_id"]: a for a in db[COL_ATTENDANCE].find({"user_id": user["id"]})}
    return jsonify([serialize_registration(r, ev_map, user_map, dept_map, team_map, att_by_reg, db) for r in regs])


@registrations_bp.post("/registrations/<int:reg_id>/cancel")
@jwt_required()
def cancel_registration(reg_id: int):
    db = get_db()
    user = current_db_user()
    reg = db[COL_REGISTRATIONS].find_one({"id": reg_id})
    if not reg:
        return jsonify({"error": "Registration not found."}), 404
    if reg["user_id"] != user["id"]:
        return jsonify({"error": "Not authorized to cancel this registration."}), 403
    if reg["status"] == "cancelled":
        return jsonify({"error": "Registration is already cancelled."}), 400
    ev = db[COL_EVENTS].find_one({"id": reg["event_id"]})
    has_att = db[COL_ATTENDANCE].find_one({"registration_id": reg["id"]}) is not None
    if has_att or (ev and ev["status"] == "completed"):
        return jsonify({"error": "Cannot cancel after attendance or event completion."}), 400

    db[COL_REGISTRATIONS].update_one({"id": reg_id}, {"$set": {"status": "cancelled"}})
    reg["status"] = "cancelled"
    notify_user(
        user["id"],
        f"Registration Cancelled: {ev['title'] if ev else ''}",
        f"Registration {reg['registration_code']} has been cancelled.",
        category="registration",
        link="/my-registrations",
    )
    record_audit(user["id"], "REGISTRATION_CANCEL", "registration", reg["id"], f"Cancelled {reg['registration_code']}")
    return jsonify(serialize_registration(reg, mdb=db))


@registrations_bp.get("/teams/my")
@jwt_required()
def my_teams():
    db = get_db()
    user = current_db_user()
    member_team_ids = {m["team_id"] for m in db[COL_TEAM_MEMBERS].find({"user_id": user["id"]}, {"team_id": 1})}
    teams = list(
        db[COL_TEAMS]
        .find({"$or": [{"leader_id": user["id"]}, {"id": {"$in": list(member_team_ids)}}]})
        .sort("created_at", DESCENDING)
    )
    ev_map = id_map(COL_EVENTS, db)
    user_map = id_map(COL_USERS, db)
    members_by_team: dict[int, list[dict]] = {}
    for m in db[COL_TEAM_MEMBERS].find():
        members_by_team.setdefault(m["team_id"], []).append(m)
    return jsonify([serialize_team(t, ev_map, user_map, members_by_team, db) for t in teams])


@registrations_bp.post("/teams/<int:team_id>/members")
@jwt_required()
def add_team_member(team_id: int):
    db = get_db()
    user = current_db_user()
    team = db[COL_TEAMS].find_one({"id": team_id})
    if not team:
        return jsonify({"error": "Team not found."}), 404
    if team["leader_id"] != user["id"]:
        return jsonify({"error": "Only the team leader can manage members."}), 403
    ev = db[COL_EVENTS].find_one({"id": team["event_id"]})
    current_count = db[COL_TEAM_MEMBERS].count_documents({"team_id": team_id})
    if ev and current_count >= ev["team_max_size"]:
        return jsonify({"error": f"Team already reached max size ({ev['team_max_size']})."}), 400

    data = request.get_json(silent=True) or {}
    m_name = (data.get("member_name") or "").strip()
    m_email = (data.get("member_email") or "").strip().lower()
    if not m_name or not m_email:
        return jsonify({"error": "Member name and email are required."}), 400

    matched = db[COL_USERS].find_one({"email": m_email})
    member = {
        "id": next_seq(COL_TEAM_MEMBERS, db),
        "team_id": team["id"],
        "user_id": matched["id"] if matched else None,
        "member_name": m_name,
        "member_email": m_email,
        "student_id": (data.get("student_id") or "").strip(),
        "role_in_team": "Member",
    }
    db[COL_TEAM_MEMBERS].insert_one(member)
    return jsonify(serialize_team(team, mdb=db)), 201
