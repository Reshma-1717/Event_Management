import os
import secrets
import smtplib
from email.message import EmailMessage

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from ..extensions import db
from ..models import Event, EventRegistration, Team, TeamMember, User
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
    user = current_db_user()
    data = request.get_json(silent=True) or {}
    event_id = data.get("event_id")
    if not event_id:
        return jsonify({"error": "event_id is required."}), 400

    ev = db.session.get(Event, int(event_id))
    if not ev:
        return jsonify({"error": "Event not found."}), 404
    if ev.status not in ("published", "registration_open"):
        return jsonify({"error": "Registrations are not currently open for this event."}), 400

    existing = EventRegistration.query.filter_by(event_id=ev.id, user_id=user.id, status="confirmed").first()
    if existing:
        return jsonify({"error": "You are already registered for this event."}), 409

    confirmed_regs = EventRegistration.query.filter_by(event_id=ev.id, status="confirmed").all()
    booked_seats = sum(r.participant_count or 1 for r in confirmed_regs)

    team_obj = None
    if ev.participation_type == "team":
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

        if participant_count < ev.team_min_size or participant_count > ev.team_max_size:
            return jsonify(
                {
                    "error": f"Team size must be between {ev.team_min_size} and {ev.team_max_size} participants (including leader)."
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

    if booked_seats + participant_count > ev.capacity:
        remaining = max(0, ev.capacity - booked_seats)
        return jsonify({"error": f"Only {remaining} seat(s) remaining for this event."}), 400

    if ev.participation_type == "team":
        team_obj = Team(
            event_id=ev.id,
            name=(data.get("team_name") or "").strip(),
            leader_id=user.id,
            team_code=f"TEAM-{secrets.token_hex(3).upper()}",
        )
        db.session.add(team_obj)
        db.session.flush()
        db.session.add(
            TeamMember(
                team_id=team_obj.id,
                user_id=user.id,
                member_name=user.full_name,
                member_email=user.email,
                student_id=user.student_id,
                role_in_team="Leader",
            )
        )
        for m in data.get("members") or []:
            m_name = (m.get("member_name") or "").strip()
            m_email = (m.get("member_email") or "").strip().lower()
            if not m_name or not m_email:
                return jsonify({"error": "Each team member must include a name and email."}), 400
            matched_user = User.query.filter_by(email=m_email).first()
            db.session.add(
                TeamMember(
                    team_id=team_obj.id,
                    user_id=matched_user.id if matched_user else None,
                    member_name=m_name,
                    member_email=m_email,
                    student_id=(m.get("student_id") or "").strip(),
                    role_in_team="Member",
                )
            )

    notify_email = (data.get("confirmation_email") or user.email).strip().lower()

    cancelled_reg = EventRegistration.query.filter_by(event_id=ev.id, user_id=user.id, status="cancelled").first()
    if cancelled_reg:
        cancelled_reg.status = "confirmed"
        cancelled_reg.team_id = team_obj.id if team_obj else None
        cancelled_reg.participant_count = participant_count
        cancelled_reg.notes = (data.get("notes") or "").strip()
        reg = cancelled_reg
    else:
        reg_code = f"VVITU-REG-{secrets.token_hex(3).upper()}"
        qr_payload = f"VVITU|REG|{reg_code}|EVENT:{ev.id}|USER:{user.id}"
        reg = EventRegistration(
            registration_code=reg_code,
            event_id=ev.id,
            user_id=user.id,
            team_id=team_obj.id if team_obj else None,
            qr_payload=qr_payload,
            qr_image_base64=generate_qr_base64(qr_payload),
            participant_count=participant_count,
            status="confirmed",
            notes=(data.get("notes") or "").strip(),
        )
        db.session.add(reg)

    db.session.flush()
    confirm_msg = (
        f"Confirmed {participant_count} participant(s) for '{ev.title}' on {ev.event_date} at {ev.venue}. "
        f"Registration ID: {reg.registration_code}. Free entry — no registration fee required."
    )
    notify_user(
        user.id,
        f"Registration Confirmed: {ev.title}",
        confirm_msg,
        category="registration",
        link="/my-registrations",
    )
    email_sent = _send_confirmation_email(
        notify_email,
        f"VVITU EventHub Confirmation: {ev.title} ({reg.registration_code})",
        confirm_msg,
    )
    record_audit(
        user.id,
        "EVENT_REGISTER",
        "registration",
        reg.id,
        f"Registered {participant_count} participant(s) for event {ev.id}",
    )
    db.session.commit()
    payload = reg.to_dict()
    payload["confirmation_message"] = (
        f"Confirmation notification delivered to your VVITU EventHub inbox and queued for {notify_email}."
        if not email_sent
        else f"Confirmation email sent to {notify_email} and saved to your Notifications."
    )
    return jsonify(payload), 201


@registrations_bp.get("/registrations/my")
@jwt_required()
def my_registrations():
    user = current_db_user()
    regs = (
        EventRegistration.query.filter_by(user_id=user.id)
        .order_by(EventRegistration.registered_at.desc())
        .all()
    )
    return jsonify([r.to_dict() for r in regs])


@registrations_bp.post("/registrations/<int:reg_id>/cancel")
@jwt_required()
def cancel_registration(reg_id: int):
    user = current_db_user()
    reg = db.session.get(EventRegistration, reg_id)
    if not reg:
        return jsonify({"error": "Registration not found."}), 404
    if reg.user_id != user.id:
        return jsonify({"error": "Not authorized to cancel this registration."}), 403
    if reg.status == "cancelled":
        return jsonify({"error": "Registration is already cancelled."}), 400
    if reg.attendance is not None or (reg.event and reg.event.status == "completed"):
        return jsonify({"error": "Cannot cancel after attendance or event completion."}), 400

    reg.status = "cancelled"
    notify_user(
        user.id,
        f"Registration Cancelled: {reg.event.title if reg.event else ''}",
        f"Registration {reg.registration_code} has been cancelled.",
        category="registration",
        link="/my-registrations",
    )
    record_audit(user.id, "REGISTRATION_CANCEL", "registration", reg.id, f"Cancelled {reg.registration_code}")
    db.session.commit()
    return jsonify(reg.to_dict())


@registrations_bp.get("/teams/my")
@jwt_required()
def my_teams():
    user = current_db_user()
    teams = (
        Team.query.outerjoin(TeamMember)
        .filter((Team.leader_id == user.id) | (TeamMember.user_id == user.id))
        .distinct()
        .order_by(Team.created_at.desc())
        .all()
    )
    return jsonify([t.to_dict() for t in teams])


@registrations_bp.post("/teams/<int:team_id>/members")
@jwt_required()
def add_team_member(team_id: int):
    user = current_db_user()
    team = db.session.get(Team, team_id)
    if not team:
        return jsonify({"error": "Team not found."}), 404
    if team.leader_id != user.id:
        return jsonify({"error": "Only the team leader can manage members."}), 403
    if len(team.members) >= team.event.team_max_size:
        return jsonify({"error": f"Team already reached max size ({team.event.team_max_size})."}), 400

    data = request.get_json(silent=True) or {}
    m_name = (data.get("member_name") or "").strip()
    m_email = (data.get("member_email") or "").strip().lower()
    if not m_name or not m_email:
        return jsonify({"error": "Member name and email are required."}), 400

    matched = User.query.filter_by(email=m_email).first()
    member = TeamMember(
        team_id=team.id,
        user_id=matched.id if matched else None,
        member_name=m_name,
        member_email=m_email,
        student_id=(data.get("student_id") or "").strip(),
        role_in_team="Member",
    )
    db.session.add(member)
    db.session.commit()
    return jsonify(team.to_dict()), 201
