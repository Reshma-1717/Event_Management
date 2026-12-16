import csv
import io

from flask import Blueprint, Response, jsonify, request
from sqlalchemy import or_

from ..extensions import db
from ..models import Attendance, Event, EventOrganizer, EventRegistration, Team
from ..utils import (
    ADMIN_ROLES,
    FACULTY_AND_ADMIN_ROLES,
    ORGANIZER_AND_UP_ROLES,
    current_db_user,
    notify_user,
    record_audit,
    roles_required,
)

organizer_bp = Blueprint("organizer", __name__, url_prefix="/api")


def _organizer_owns_event(user, event: Event) -> bool:
    if user.role.name in FACULTY_AND_ADMIN_ROLES:
        return True
    if event.created_by_id == user.id:
        return True
    return any(o.user_id == user.id for o in event.organizers)


@organizer_bp.get("/organizer/events")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def list_assigned_events():
    user = current_db_user()
    if user.role.name in ADMIN_ROLES or user.role.name in FACULTY_AND_ADMIN_ROLES:
        events = Event.query.order_by(Event.event_date.asc()).all()
    else:
        events = (
            Event.query.outerjoin(EventOrganizer)
            .filter(or_(Event.created_by_id == user.id, EventOrganizer.user_id == user.id))
            .distinct()
            .order_by(Event.event_date.asc())
            .all()
        )
    return jsonify([e.to_dict() for e in events])


@organizer_bp.get("/organizer/events/<int:event_id>/participants")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def event_participants(event_id: int):
    user = current_db_user()
    ev = db.session.get(Event, event_id)
    if not ev:
        return jsonify({"error": "Event not found."}), 404
    if not _organizer_owns_event(user, ev):
        return jsonify({"error": "You can only access participants for events assigned to you."}), 403

    regs = (
        EventRegistration.query.filter_by(event_id=ev.id)
        .order_by(EventRegistration.registered_at.desc())
        .all()
    )
    teams = Team.query.filter_by(event_id=ev.id).all()
    return jsonify(
        {
            "event": ev.to_dict(),
            "participants": [r.to_dict() for r in regs],
            "teams": [t.to_dict() for t in teams],
        }
    )


@organizer_bp.get("/organizer/events/<int:event_id>/participants/export")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def export_participants_csv(event_id: int):
    user = current_db_user()
    ev = db.session.get(Event, event_id)
    if not ev:
        return jsonify({"error": "Event not found."}), 404
    if not _organizer_owns_event(user, ev):
        return jsonify({"error": "You can only export participants for events assigned to you."}), 403

    regs = EventRegistration.query.filter_by(event_id=ev.id).order_by(EventRegistration.id.asc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["Registration Code", "Full Name", "Email", "Student ID", "Department", "Team", "Status", "Attended", "Registered At"]
    )
    for r in regs:
        writer.writerow(
            [
                r.registration_code,
                r.user.full_name if r.user else "",
                r.user.email if r.user else "",
                r.user.student_id if r.user else "",
                r.user.department.code if r.user and r.user.department else "",
                r.team.name if r.team else "Solo",
                r.status,
                "Yes" if r.attendance else "No",
                r.registered_at.isoformat() if r.registered_at else "",
            ]
        )
    record_audit(user.id, "PARTICIPANTS_EXPORT", "event", ev.id, f"Exported {len(regs)} participants CSV")
    db.session.commit()
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=vvitu_event_{ev.id}_participants.csv"},
    )


@organizer_bp.post("/attendance/scan")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def scan_qr_attendance():
    user = current_db_user()
    data = request.get_json(silent=True) or {}
    code_or_payload = (data.get("qr_payload") or data.get("registration_code") or "").strip()
    event_id_filter = data.get("event_id")

    if not code_or_payload:
        return jsonify({"error": "QR payload or registration code is required."}), 400

    reg = EventRegistration.query.filter(
        or_(
            EventRegistration.qr_payload == code_or_payload,
            EventRegistration.registration_code == code_or_payload,
        )
    ).first()
    if not reg:
        return jsonify({"error": "Invalid QR code or registration ID."}), 404
    if event_id_filter and reg.event_id != int(event_id_filter):
        return jsonify({"error": "This QR ticket belongs to a different event."}), 400
    if reg.status != "confirmed":
        return jsonify({"error": "This registration has been cancelled."}), 400
    if not _organizer_owns_event(user, reg.event):
        return jsonify({"error": "You are not assigned to scan attendance for this event."}), 403

    if reg.attendance is not None:
        return jsonify({"error": "Duplicate attendance blocked: participant is already checked in."}), 409

    att = Attendance(
        registration_id=reg.id,
        event_id=reg.event_id,
        user_id=reg.user_id,
        marked_by_id=user.id,
    )
    db.session.add(att)
    notify_user(
        reg.user_id,
        f"Attendance Verified: {reg.event.title}",
        f"Your attendance for '{reg.event.title}' was verified.",
        category="attendance",
        link="/my-registrations",
    )
    record_audit(user.id, "ATTENDANCE_MARK", "attendance", reg.id, f"Marked attendance for {reg.registration_code}")
    db.session.commit()
    return jsonify({"message": "Attendance marked successfully.", "attendance": att.to_dict(), "registration": reg.to_dict()}), 201


@organizer_bp.get("/attendance/event/<int:event_id>")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def list_event_attendance(event_id: int):
    user = current_db_user()
    ev = db.session.get(Event, event_id)
    if not ev:
        return jsonify({"error": "Event not found."}), 404
    if not _organizer_owns_event(user, ev):
        return jsonify({"error": "Not authorized for this event."}), 403
    records = Attendance.query.filter_by(event_id=ev.id).order_by(Attendance.marked_at.desc()).all()
    return jsonify([a.to_dict() for a in records])


@organizer_bp.get("/organizer/reports")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def organizer_reports():
    user = current_db_user()
    if user.role.name in FACULTY_AND_ADMIN_ROLES:
        events = Event.query.order_by(Event.event_date.desc()).all()
    else:
        events = (
            Event.query.outerjoin(EventOrganizer)
            .filter(or_(Event.created_by_id == user.id, EventOrganizer.user_id == user.id))
            .distinct()
            .order_by(Event.event_date.desc())
            .all()
        )
    report_rows = []
    for ev in events:
        confirmed = EventRegistration.query.filter_by(event_id=ev.id, status="confirmed").count()
        attended = Attendance.query.filter_by(event_id=ev.id).count()
        report_rows.append(
            {
                "event_id": ev.id,
                "title": ev.title,
                "date": ev.event_date,
                "status": ev.status,
                "department_code": ev.organizing_department.code if ev.organizing_department else "ALL",
                "capacity": ev.capacity,
                "confirmed_registrations": confirmed,
                "attendance_count": attended,
                "attendance_rate": round((attended / confirmed) * 100, 1) if confirmed else 0.0,
            }
        )
    return jsonify(report_rows)
