from flask import Blueprint, jsonify, request
from sqlalchemy import func

from ..extensions import db
from ..models import (
    Approval,
    Attendance,
    AuditLog,
    Department,
    Event,
    EventOrganizer,
    EventRegistration,
    PlatformSetting,
    Role,
    User,
)
from ..utils import (
    ADMIN_ROLES,
    FACULTY_AND_ADMIN_ROLES,
    ROLE_STUDENT,
    ROLE_SUPER_ADMIN,
    current_db_user,
    notify_user,
    record_audit,
    roles_required,
)

faculty_admin_bp = Blueprint("faculty_admin", __name__, url_prefix="/api")


@faculty_admin_bp.get("/approvals")
@roles_required(*FACULTY_AND_ADMIN_ROLES)
def list_approvals():
    pending_events = Event.query.filter_by(status="pending_approval").order_by(Event.created_at.desc()).all()
    history = Approval.query.order_by(Approval.decided_at.desc()).limit(30).all()
    return jsonify(
        {
            "pending_events": [e.to_dict(include_details=True) for e in pending_events],
            "history": [
                {
                    **a.to_dict(),
                    "event_title": a.event.title if a.event else "",
                }
                for a in history
            ],
        }
    )


@faculty_admin_bp.post("/approvals/<int:event_id>")
@roles_required(*FACULTY_AND_ADMIN_ROLES)
def decide_approval(event_id: int):
    user = current_db_user()
    ev = db.session.get(Event, event_id)
    if not ev:
        return jsonify({"error": "Event not found."}), 404

    data = request.get_json(silent=True) or {}
    decision = (data.get("decision") or "").strip().lower()
    remarks = (data.get("remarks") or "").strip()
    publish_immediately = bool(data.get("publish", True))

    if decision not in ("approved", "rejected"):
        return jsonify({"error": "Decision must be 'approved' or 'rejected'."}), 400

    approval = Approval(
        event_id=ev.id,
        reviewer_id=user.id,
        decision=decision,
        remarks=remarks,
    )
    db.session.add(approval)

    if decision == "approved":
        ev.status = "registration_open" if publish_immediately else "approved"
        msg = f"Your event '{ev.title}' was approved by {user.full_name}."
    else:
        ev.status = "draft"
        msg = f"Your event '{ev.title}' was returned to draft by {user.full_name}. Remarks: {remarks or 'None'}"

    notify_user(ev.created_by_id, f"Event {decision.title()}: {ev.title}", msg, category="approval", link="/organizer")
    record_audit(user.id, f"EVENT_{decision.upper()}", "event", ev.id, remarks or decision)
    db.session.commit()
    return jsonify({"event": ev.to_dict(include_details=True), "approval": approval.to_dict()})


@faculty_admin_bp.post("/faculty/assign-organizer")
@roles_required(*FACULTY_AND_ADMIN_ROLES)
def assign_student_organizer():
    actor = current_db_user()
    data = request.get_json(silent=True) or {}
    event_id = data.get("event_id")
    user_id = data.get("user_id")
    designation = (data.get("designation") or "Student Coordinator").strip()

    if not event_id or not user_id:
        return jsonify({"error": "event_id and user_id are required."}), 400
    ev = db.session.get(Event, int(event_id))
    target_user = db.session.get(User, int(user_id))
    if not ev or not target_user:
        return jsonify({"error": "Event or user not found."}), 404

    existing = EventOrganizer.query.filter_by(event_id=ev.id, user_id=target_user.id).first()
    if existing:
        existing.designation = designation
    else:
        db.session.add(EventOrganizer(event_id=ev.id, user_id=target_user.id, designation=designation))

    notify_user(
        target_user.id,
        f"Organizer Assignment: {ev.title}",
        f"You have been assigned as {designation} for '{ev.title}'.",
        category="assignment",
        link="/organizer",
    )
    record_audit(actor.id, "ASSIGN_ORGANIZER", "event", ev.id, f"Assigned {target_user.email} as {designation}")
    db.session.commit()
    return jsonify(ev.to_dict(include_details=True))


@faculty_admin_bp.get("/admin/overview")
@roles_required(*FACULTY_AND_ADMIN_ROLES)
def admin_overview():
    total_events = Event.query.count()
    upcoming_events = Event.query.filter(Event.status.in_(("published", "registration_open", "approved"))).count()
    completed_events = Event.query.filter_by(status="completed").count()
    pending_approvals = Event.query.filter_by(status="pending_approval").count()
    total_students = User.query.join(Role).filter(Role.name == ROLE_STUDENT).count()
    total_users = User.query.count()
    total_registrations = EventRegistration.query.filter_by(status="confirmed").count()
    total_attendance = Attendance.query.count()

    depts = Department.query.order_by(Department.code.asc()).all()
    dept_analytics = []
    for d in depts:
        ev_count = Event.query.filter_by(organizing_department_id=d.id).count()
        reg_count = (
            db.session.query(func.count(EventRegistration.id))
            .join(Event, Event.id == EventRegistration.event_id)
            .filter(Event.organizing_department_id == d.id, EventRegistration.status == "confirmed")
            .scalar()
            or 0
        )
        dept_analytics.append(
            {
                "department_id": d.id,
                "code": d.code,
                "name": d.name,
                "events": ev_count,
                "registrations": reg_count,
            }
        )

    college_wide_events = Event.query.filter(Event.organizing_department_id.is_(None)).count()
    college_wide_regs = (
        db.session.query(func.count(EventRegistration.id))
        .join(Event, Event.id == EventRegistration.event_id)
        .filter(Event.organizing_department_id.is_(None), EventRegistration.status == "confirmed")
        .scalar()
        or 0
    )
    dept_analytics.append(
        {
            "department_id": None,
            "code": "CAMPUS",
            "name": "College-Wide / Multi-Branch",
            "events": college_wide_events,
            "registrations": college_wide_regs,
        }
    )

    return jsonify(
        {
            "metrics": {
                "total_events": total_events,
                "upcoming_events": upcoming_events,
                "completed_events": completed_events,
                "pending_approvals": pending_approvals,
                "total_students": total_students,
                "total_users": total_users,
                "total_registrations": total_registrations,
                "total_attendance": total_attendance,
            },
            "department_analytics": dept_analytics,
        }
    )


@faculty_admin_bp.get("/admin/users")
@roles_required(*FACULTY_AND_ADMIN_ROLES)
def list_users():
    page = max(1, request.args.get("page", default=1, type=int))
    per_page = min(100, max(1, request.args.get("per_page", default=25, type=int)))
    role_filter = (request.args.get("role") or "").strip()

    query = User.query
    if role_filter:
        query = query.join(Role).filter(Role.name == role_filter)

    paginated = query.order_by(User.id.asc()).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify(
        {
            "items": [u.to_dict() for u in paginated.items],
            "total": paginated.total,
            "page": paginated.page,
            "pages": paginated.pages,
        }
    )


@faculty_admin_bp.patch("/admin/users/<int:user_id>/role")
@roles_required(*ADMIN_ROLES)
def update_user_role(user_id: int):
    actor = current_db_user()
    target = db.session.get(User, user_id)
    if not target:
        return jsonify({"error": "User not found."}), 404

    data = request.get_json(silent=True) or {}
    new_role_name = (data.get("role") or "").strip()
    new_role = Role.query.filter_by(name=new_role_name).first()
    if not new_role:
        return jsonify({"error": "Invalid role specified."}), 400

    if (new_role_name in ADMIN_ROLES or target.role.name in ADMIN_ROLES) and actor.role.name != ROLE_SUPER_ADMIN:
        return jsonify({"error": "Only Super Admin can modify administrator roles."}), 403
    if target.id == actor.id and new_role_name != actor.role.name:
        return jsonify({"error": "You cannot change your own role."}), 400

    old_role = target.role.name
    target.role_id = new_role.id
    record_audit(actor.id, "USER_ROLE_CHANGE", "user", target.id, f"{old_role} -> {new_role_name}")
    db.session.commit()
    return jsonify(target.to_dict())


@faculty_admin_bp.patch("/admin/users/<int:user_id>/status")
@roles_required(*ADMIN_ROLES)
def toggle_user_status(user_id: int):
    actor = current_db_user()
    target = db.session.get(User, user_id)
    if not target:
        return jsonify({"error": "User not found."}), 404
    if target.id == actor.id:
        return jsonify({"error": "You cannot deactivate your own account."}), 400

    data = request.get_json(silent=True) or {}
    target.is_active = bool(data.get("is_active", not target.is_active))
    record_audit(actor.id, "USER_STATUS_CHANGE", "user", target.id, f"is_active={target.is_active}")
    db.session.commit()
    return jsonify(target.to_dict())


@faculty_admin_bp.get("/admin/audit-logs")
@roles_required(*ADMIN_ROLES)
def list_audit_logs():
    page = max(1, request.args.get("page", default=1, type=int))
    per_page = min(100, max(1, request.args.get("per_page", default=30, type=int)))
    paginated = AuditLog.query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return jsonify(
        {
            "items": [log.to_dict() for log in paginated.items],
            "total": paginated.total,
            "page": paginated.page,
            "pages": paginated.pages,
        }
    )


@faculty_admin_bp.get("/admin/settings")
@roles_required(*ADMIN_ROLES)
def get_settings():
    rows = PlatformSetting.query.order_by(PlatformSetting.key.asc()).all()
    return jsonify({r.key: r.value for r in rows})


@faculty_admin_bp.patch("/admin/settings")
@roles_required(ROLE_SUPER_ADMIN)
def update_settings():
    actor = current_db_user()
    data = request.get_json(silent=True) or {}
    for k, v in data.items():
        row = db.session.get(PlatformSetting, str(k))
        if row:
            row.value = str(v)
        else:
            db.session.add(PlatformSetting(key=str(k), value=str(v)))
    record_audit(actor.id, "SETTINGS_UPDATE", "platform", "settings", f"Updated keys: {', '.join(data.keys())}")
    db.session.commit()
    rows = PlatformSetting.query.all()
    return jsonify({r.key: r.value for r in rows})
