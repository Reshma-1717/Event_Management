import csv
import io

from flask import Blueprint, Response, jsonify, request
from pymongo import ASCENDING, DESCENDING

from ..cache import invalidate_db_cache
from ..extensions import get_db
from ..models import (
    COL_ATTENDANCE,
    COL_DEPARTMENTS,
    COL_EVENT_ORGANIZERS,
    COL_EVENTS,
    COL_REGISTRATIONS,
    COL_TEAM_MEMBERS,
    COL_TEAMS,
    COL_USERS,
    build_event_lookups,
    id_map,
    iso_str,
    next_seq,
    serialize_attendance,
    serialize_event,
    serialize_registration,
    serialize_team,
    utcnow,
)
from ..utils import (
    ADMIN_ROLES,
    FACULTY_AND_ADMIN_ROLES,
    ORGANIZER_AND_UP_ROLES,
    current_db_user,
    notify_user,
    record_audit,
    roles_required,
    user_role_name,
)

organizer_bp = Blueprint("organizer", __name__, url_prefix="/api")


# Check whether a student organizer, faculty coordinator, or admin is authorized to manage an event.
def _organizer_owns_event(user: dict, event: dict, db) -> bool:
    role_name = user.get("role_name") or user_role_name(user)
    if role_name in FACULTY_AND_ADMIN_ROLES:
        return True
    if event["created_by_id"] == user["id"]:
        return True
    return db[COL_EVENT_ORGANIZERS].find_one({"event_id": event["id"], "user_id": user["id"]}) is not None


# Build a MongoDB filter matching all events assigned to or created by the organizer.
def _assigned_events_query(user: dict, db) -> dict:
    role_name = user.get("role_name") or user_role_name(user)
    if role_name in ADMIN_ROLES or role_name in FACULTY_AND_ADMIN_ROLES:
        return {}
    assigned_ids = [o["event_id"] for o in db[COL_EVENT_ORGANIZERS].find({"user_id": user["id"]}, {"event_id": 1})]
    return {"$or": [{"created_by_id": user["id"]}, {"id": {"$in": assigned_ids}}]}


# Return events owned by or assigned to the authenticated organizer.
@organizer_bp.get("/organizer/events")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def list_assigned_events():
    db = get_db()
    user = current_db_user()
    filt = _assigned_events_query(user, db)
    events = list(db[COL_EVENTS].find(filt).sort("event_date", ASCENDING))
    lookups = build_event_lookups(db)
    return jsonify([serialize_event(e, mdb=db, lookups=lookups) for e in events])


# Return registered participants and teams for an organizer-managed event.
@organizer_bp.get("/organizer/events/<int:event_id>/participants")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def event_participants(event_id: int):
    db = get_db()
    user = current_db_user()
    ev = db[COL_EVENTS].find_one({"id": event_id})
    if not ev:
        return jsonify({"error": "Event not found."}), 404
    if not _organizer_owns_event(user, ev, db):
        return jsonify({"error": "You can only access participants for events assigned to you."}), 403

    regs = list(db[COL_REGISTRATIONS].find({"event_id": ev["id"]}).sort("registered_at", DESCENDING))
    teams = list(db[COL_TEAMS].find({"event_id": ev["id"]}))
    user_map = id_map(COL_USERS, db)
    dept_map = id_map(COL_DEPARTMENTS, db)
    team_map = {t["id"]: t for t in teams}
    att_by_reg = {a["registration_id"]: a for a in db[COL_ATTENDANCE].find({"event_id": ev["id"]})}
    ev_map = {ev["id"]: ev}

    members_by_team: dict[int, list[dict]] = {}
    if team_map:
        for m in db[COL_TEAM_MEMBERS].find({"team_id": {"$in": list(team_map.keys())}}):
            members_by_team.setdefault(m["team_id"], []).append(m)

    return jsonify(
        {
            "event": serialize_event(ev, mdb=db),
            "participants": [serialize_registration(r, ev_map, user_map, dept_map, team_map, att_by_reg, db) for r in regs],
            "teams": [serialize_team(t, ev_map, user_map, members_by_team, db) for t in teams],
        }
    )


# Export event participants and attendance status as a downloadable CSV file.
@organizer_bp.get("/organizer/events/<int:event_id>/participants/export")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def export_participants_csv(event_id: int):
    db = get_db()
    user = current_db_user()
    ev = db[COL_EVENTS].find_one({"id": event_id})
    if not ev:
        return jsonify({"error": "Event not found."}), 404
    if not _organizer_owns_event(user, ev, db):
        return jsonify({"error": "You can only export participants for events assigned to you."}), 403

    regs = list(db[COL_REGISTRATIONS].find({"event_id": ev["id"]}).sort("id", ASCENDING))
    user_map = id_map(COL_USERS, db)
    dept_map = id_map(COL_DEPARTMENTS, db)
    team_map = {t["id"]: t for t in db[COL_TEAMS].find({"event_id": ev["id"]})}
    att_reg_ids = {a["registration_id"] for a in db[COL_ATTENDANCE].find({"event_id": ev["id"]}, {"registration_id": 1})}

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["Registration Code", "Full Name", "Email", "Student ID", "Department", "Team", "Status", "Attended", "Registered At"]
    )
    for r in regs:
        u = user_map.get(r["user_id"])
        u_dept = dept_map.get(u.get("department_id")) if u else None
        team = team_map.get(r.get("team_id")) if r.get("team_id") else None
        writer.writerow(
            [
                r["registration_code"],
                u["full_name"] if u else "",
                u["email"] if u else "",
                u.get("student_id", "") if u else "",
                u_dept["code"] if u_dept else "",
                team["name"] if team else "Solo",
                r["status"],
                "Yes" if r["id"] in att_reg_ids else "No",
                iso_str(r.get("registered_at")) or "",
            ]
        )
    record_audit(user["id"], "PARTICIPANTS_EXPORT", "event", ev["id"], f"Exported {len(regs)} participants CSV")
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=vvitu_event_{ev['id']}_participants.csv"},
    )


# Verify a registration confirmation code or QR payload to mark attendance and block duplicates.
@organizer_bp.post("/attendance/scan")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def scan_qr_attendance():
    db = get_db()
    user = current_db_user()
    data = request.get_json(silent=True) or {}
    code_or_payload = (data.get("qr_payload") or data.get("registration_code") or "").strip()
    event_id_filter = data.get("event_id")

    if not code_or_payload:
        return jsonify({"error": "QR payload or registration code is required."}), 400

    reg = db[COL_REGISTRATIONS].find_one(
        {"$or": [{"qr_payload": code_or_payload}, {"registration_code": code_or_payload}]}
    )
    if not reg:
        return jsonify({"error": "Invalid QR code or registration ID."}), 404
    if event_id_filter and reg["event_id"] != int(event_id_filter):
        return jsonify({"error": "This QR ticket belongs to a different event."}), 400
    if reg["status"] != "confirmed":
        return jsonify({"error": "This registration has been cancelled."}), 400

    ev = db[COL_EVENTS].find_one({"id": reg["event_id"]})
    if not ev or not _organizer_owns_event(user, ev, db):
        return jsonify({"error": "You are not assigned to scan attendance for this event."}), 403

    if db[COL_ATTENDANCE].find_one({"registration_id": reg["id"]}) is not None:
        return jsonify({"error": "Duplicate attendance blocked: participant is already checked in."}), 409

    att = {
        "id": next_seq(COL_ATTENDANCE, db),
        "registration_id": reg["id"],
        "event_id": reg["event_id"],
        "user_id": reg["user_id"],
        "marked_by_id": user["id"],
        "marked_at": utcnow(),
    }
    db[COL_ATTENDANCE].insert_one(att)
    invalidate_db_cache(db)
    notify_user(
        reg["user_id"],
        f"Attendance Verified: {ev['title']}",
        f"Your attendance for '{ev['title']}' was verified.",
        category="attendance",
        link="/my-registrations",
    )
    record_audit(user["id"], "ATTENDANCE_MARK", "attendance", reg["id"], f"Marked attendance for {reg['registration_code']}")
    return jsonify(
        {
            "message": "Attendance marked successfully.",
            "attendance": serialize_attendance(att, mdb=db),
            "registration": serialize_registration(reg, mdb=db),
        }
    ), 201


# List all checked-in attendance records for a specific event.
@organizer_bp.get("/attendance/event/<int:event_id>")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def list_event_attendance(event_id: int):
    db = get_db()
    user = current_db_user()
    ev = db[COL_EVENTS].find_one({"id": event_id})
    if not ev:
        return jsonify({"error": "Event not found."}), 404
    if not _organizer_owns_event(user, ev, db):
        return jsonify({"error": "Not authorized for this event."}), 403
    records = list(db[COL_ATTENDANCE].find({"event_id": ev["id"]}).sort("marked_at", DESCENDING))
    reg_map = {r["id"]: r for r in db[COL_REGISTRATIONS].find({"event_id": ev["id"]})}
    user_map = id_map(COL_USERS, db)
    return jsonify([serialize_attendance(a, reg_map, user_map, db) for a in records])


# Compute registration counts, attendance counts, and turnout rates across assigned events.
@organizer_bp.get("/organizer/reports")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def organizer_reports():
    db = get_db()
    user = current_db_user()
    filt = _assigned_events_query(user, db)
    events = list(db[COL_EVENTS].find(filt).sort("event_date", DESCENDING))
    dept_map = id_map(COL_DEPARTMENTS, db)

    report_rows = []
    for ev in events:
        confirmed = db[COL_REGISTRATIONS].count_documents({"event_id": ev["id"], "status": "confirmed"})
        attended = db[COL_ATTENDANCE].count_documents({"event_id": ev["id"]})
        dept = dept_map.get(ev.get("organizing_department_id")) if ev.get("organizing_department_id") else None
        report_rows.append(
            {
                "event_id": ev["id"],
                "title": ev["title"],
                "date": ev["event_date"],
                "status": ev["status"],
                "department_code": dept["code"] if dept else "ALL",
                "capacity": ev["capacity"],
                "confirmed_registrations": confirmed,
                "attendance_count": attended,
                "attendance_rate": round((attended / confirmed) * 100, 1) if confirmed else 0.0,
            }
        )
    return jsonify(report_rows)
