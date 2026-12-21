import math

from flask import Blueprint, jsonify, request
from pymongo import ASCENDING, DESCENDING

from ..cache import invalidate_db_cache
from ..extensions import get_db
from ..models import (
    COL_APPROVALS,
    COL_ATTENDANCE,
    COL_AUDIT_LOGS,
    COL_BRANCHES,
    COL_DEPARTMENTS,
    COL_EVENT_ORGANIZERS,
    COL_EVENTS,
    COL_REGISTRATIONS,
    COL_ROLES,
    COL_SETTINGS,
    COL_USERS,
    build_event_lookups,
    id_map,
    next_seq,
    serialize_approval,
    serialize_audit,
    serialize_event,
    serialize_user,
    utcnow,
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
    user_role_name,
)

faculty_admin_bp = Blueprint("faculty_admin", __name__, url_prefix="/api")


# List pending event proposals awaiting review along with recent approval decisions.
@faculty_admin_bp.get("/approvals")
@roles_required(*FACULTY_AND_ADMIN_ROLES)
def list_approvals():
    db = get_db()
    pending_events = list(db[COL_EVENTS].find({"status": "pending_approval"}).sort("created_at", DESCENDING))
    history = list(db[COL_APPROVALS].find().sort("decided_at", DESCENDING).limit(30))
    lookups = build_event_lookups(db)
    ev_map = id_map(COL_EVENTS, db)
    user_map = lookups["user_map"]
    return jsonify(
        {
            "pending_events": [serialize_event(e, include_details=True, mdb=db, lookups=lookups) for e in pending_events],
            "history": [
                {
                    **serialize_approval(a, user_map, db),
                    "event_title": ev_map[a["event_id"]]["title"] if a["event_id"] in ev_map else "",
                }
                for a in history
            ],
        }
    )


# Record faculty/admin approval or rejection for an event proposal and notify the organizer.
@faculty_admin_bp.post("/approvals/<int:event_id>")
@roles_required(*FACULTY_AND_ADMIN_ROLES)
def decide_approval(event_id: int):
    db = get_db()
    user = current_db_user()
    ev = db[COL_EVENTS].find_one({"id": event_id})
    if not ev:
        return jsonify({"error": "Event not found."}), 404

    data = request.get_json(silent=True) or {}
    decision = (data.get("decision") or "").strip().lower()
    remarks = (data.get("remarks") or "").strip()
    publish_immediately = bool(data.get("publish", True))

    if decision not in ("approved", "rejected"):
        return jsonify({"error": "Decision must be 'approved' or 'rejected'."}), 400

    approval = {
        "id": next_seq(COL_APPROVALS, db),
        "event_id": ev["id"],
        "reviewer_id": user["id"],
        "decision": decision,
        "remarks": remarks,
        "decided_at": utcnow(),
    }
    db[COL_APPROVALS].insert_one(approval)

    if decision == "approved":
        new_status = "registration_open" if publish_immediately else "approved"
        msg = f"Your event '{ev['title']}' was approved by {user['full_name']}."
    else:
        new_status = "draft"
        msg = f"Your event '{ev['title']}' was returned to draft by {user['full_name']}. Remarks: {remarks or 'None'}"

    db[COL_EVENTS].update_one({"id": ev["id"]}, {"$set": {"status": new_status, "updated_at": utcnow()}})
    ev["status"] = new_status
    invalidate_db_cache(db)

    notify_user(ev["created_by_id"], f"Event {decision.title()}: {ev['title']}", msg, category="approval", link="/organizer")
    record_audit(user["id"], f"EVENT_{decision.upper()}", "event", ev["id"], remarks or decision)
    return jsonify({"event": serialize_event(ev, include_details=True, mdb=db), "approval": serialize_approval(approval, mdb=db)})


# Assign a user as student organizer with a designation for a specific event.
@faculty_admin_bp.post("/faculty/assign-organizer")
@roles_required(*FACULTY_AND_ADMIN_ROLES)
def assign_student_organizer():
    db = get_db()
    actor = current_db_user()
    data = request.get_json(silent=True) or {}
    event_id = data.get("event_id")
    user_id = data.get("user_id")
    designation = (data.get("designation") or "Student Coordinator").strip()

    if not event_id or not user_id:
        return jsonify({"error": "event_id and user_id are required."}), 400
    ev = db[COL_EVENTS].find_one({"id": int(event_id)})
    target_user = db[COL_USERS].find_one({"id": int(user_id)})
    if not ev or not target_user:
        return jsonify({"error": "Event or user not found."}), 404

    existing = db[COL_EVENT_ORGANIZERS].find_one({"event_id": ev["id"], "user_id": target_user["id"]})
    if existing:
        db[COL_EVENT_ORGANIZERS].update_one({"id": existing["id"]}, {"$set": {"designation": designation}})
    else:
        db[COL_EVENT_ORGANIZERS].insert_one(
            {
                "id": next_seq(COL_EVENT_ORGANIZERS, db),
                "event_id": ev["id"],
                "user_id": target_user["id"],
                "designation": designation,
            }
        )

    invalidate_db_cache(db)
    notify_user(
        target_user["id"],
        f"Organizer Assignment: {ev['title']}",
        f"You have been assigned as {designation} for '{ev['title']}'.",
        category="assignment",
        link="/organizer",
    )
    record_audit(actor["id"], "ASSIGN_ORGANIZER", "event", ev["id"], f"Assigned {target_user['email']} as {designation}")
    return jsonify(serialize_event(ev, include_details=True, mdb=db))


# Aggregate live MongoDB metrics and department-wise event/registration analytics for dashboards.
@faculty_admin_bp.get("/admin/overview")
@roles_required(*FACULTY_AND_ADMIN_ROLES)
def admin_overview():
    db = get_db()
    total_events = db[COL_EVENTS].count_documents({})
    upcoming_events = db[COL_EVENTS].count_documents({"status": {"$in": ["published", "registration_open", "approved"]}})
    completed_events = db[COL_EVENTS].count_documents({"status": "completed"})
    pending_approvals = db[COL_EVENTS].count_documents({"status": "pending_approval"})

    student_role = db[COL_ROLES].find_one({"name": ROLE_STUDENT})
    total_students = db[COL_USERS].count_documents({"role_id": student_role["id"]}) if student_role else 0
    total_users = db[COL_USERS].count_documents({})
    total_registrations = db[COL_REGISTRATIONS].count_documents({"status": "confirmed"})
    total_attendance = db[COL_ATTENDANCE].count_documents({})

    event_dept_by_id: dict[int, int | None] = {}
    events_per_dept: dict[int | None, int] = {}
    for ev in db[COL_EVENTS].find({}, {"id": 1, "organizing_department_id": 1}):
        d_id = ev.get("organizing_department_id")
        event_dept_by_id[ev["id"]] = d_id
        events_per_dept[d_id] = events_per_dept.get(d_id, 0) + 1

    regs_per_dept: dict[int | None, int] = {}
    for reg in db[COL_REGISTRATIONS].find({"status": "confirmed"}, {"event_id": 1}):
        d_id = event_dept_by_id.get(reg["event_id"])
        regs_per_dept[d_id] = regs_per_dept.get(d_id, 0) + 1

    depts = list(db[COL_DEPARTMENTS].find().sort("code", ASCENDING))
    dept_analytics = [
        {
            "department_id": d["id"],
            "code": d["code"],
            "name": d["name"],
            "events": events_per_dept.get(d["id"], 0),
            "registrations": regs_per_dept.get(d["id"], 0),
        }
        for d in depts
    ]
    dept_analytics.append(
        {
            "department_id": None,
            "code": "CAMPUS",
            "name": "College-Wide / Multi-Branch",
            "events": events_per_dept.get(None, 0),
            "registrations": regs_per_dept.get(None, 0),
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


# Return paginated platform users optionally filtered by role name.
@faculty_admin_bp.get("/admin/users")
@roles_required(*FACULTY_AND_ADMIN_ROLES)
def list_users():
    db = get_db()
    page = max(1, request.args.get("page", default=1, type=int))
    per_page = min(100, max(1, request.args.get("per_page", default=25, type=int)))
    role_filter = (request.args.get("role") or "").strip()

    filt: dict = {}
    if role_filter:
        role_doc = db[COL_ROLES].find_one({"name": role_filter})
        if not role_doc:
            return jsonify({"items": [], "total": 0, "page": page, "pages": 0})
        filt["role_id"] = role_doc["id"]

    total = db[COL_USERS].count_documents(filt)
    pages = max(1, math.ceil(total / per_page)) if total else 0
    users = list(db[COL_USERS].find(filt).sort("id", ASCENDING).skip((page - 1) * per_page).limit(per_page))
    role_map = id_map(COL_ROLES, db)
    dept_map = id_map(COL_DEPARTMENTS, db)
    branch_map = id_map(COL_BRANCHES, db)
    return jsonify(
        {
            "items": [serialize_user(u, role_map, dept_map, branch_map, db) for u in users],
            "total": total,
            "page": page,
            "pages": pages,
        }
    )


# Update a target user's RBAC role while protecting admin-level escalation.
@faculty_admin_bp.patch("/admin/users/<int:user_id>/role")
@roles_required(*ADMIN_ROLES)
def update_user_role(user_id: int):
    db = get_db()
    actor = current_db_user()
    target = db[COL_USERS].find_one({"id": user_id})
    if not target:
        return jsonify({"error": "User not found."}), 404

    data = request.get_json(silent=True) or {}
    new_role_name = (data.get("role") or "").strip()
    new_role = db[COL_ROLES].find_one({"name": new_role_name})
    if not new_role:
        return jsonify({"error": "Invalid role specified."}), 400

    target_role_name = user_role_name(target)
    actor_role_name = actor.get("role_name") or user_role_name(actor)
    if (new_role_name in ADMIN_ROLES or target_role_name in ADMIN_ROLES) and actor_role_name != ROLE_SUPER_ADMIN:
        return jsonify({"error": "Only Super Admin can modify administrator roles."}), 403
    if target["id"] == actor["id"] and new_role_name != actor_role_name:
        return jsonify({"error": "You cannot change your own role."}), 400

    db[COL_USERS].update_one({"id": target["id"]}, {"$set": {"role_id": new_role["id"]}})
    target["role_id"] = new_role["id"]
    record_audit(actor["id"], "USER_ROLE_CHANGE", "user", target["id"], f"{target_role_name} -> {new_role_name}")
    return jsonify(serialize_user(target, mdb=db))


# Activate or deactivate a user account in the administrative console.
@faculty_admin_bp.patch("/admin/users/<int:user_id>/status")
@roles_required(*ADMIN_ROLES)
def toggle_user_status(user_id: int):
    db = get_db()
    actor = current_db_user()
    target = db[COL_USERS].find_one({"id": user_id})
    if not target:
        return jsonify({"error": "User not found."}), 404
    if target["id"] == actor["id"]:
        return jsonify({"error": "You cannot deactivate your own account."}), 400

    data = request.get_json(silent=True) or {}
    new_active = bool(data.get("is_active", not target.get("is_active", True)))
    db[COL_USERS].update_one({"id": target["id"]}, {"$set": {"is_active": new_active}})
    target["is_active"] = new_active
    record_audit(actor["id"], "USER_STATUS_CHANGE", "user", target["id"], f"is_active={new_active}")
    return jsonify(serialize_user(target, mdb=db))


# Return paginated chronological audit trail logs for administrators.
@faculty_admin_bp.get("/admin/audit-logs")
@roles_required(*ADMIN_ROLES)
def list_audit_logs():
    db = get_db()
    page = max(1, request.args.get("page", default=1, type=int))
    per_page = min(100, max(1, request.args.get("per_page", default=30, type=int)))
    total = db[COL_AUDIT_LOGS].count_documents({})
    pages = max(1, math.ceil(total / per_page)) if total else 0
    logs = list(
        db[COL_AUDIT_LOGS]
        .find()
        .sort([("created_at", DESCENDING), ("id", DESCENDING)])
        .skip((page - 1) * per_page)
        .limit(per_page)
    )
    user_map = id_map(COL_USERS, db)
    return jsonify(
        {
            "items": [serialize_audit(log, user_map, db) for log in logs],
            "total": total,
            "page": page,
            "pages": pages,
        }
    )


# Return all platform configuration key-value settings.
@faculty_admin_bp.get("/admin/settings")
@roles_required(*ADMIN_ROLES)
def get_settings():
    rows = list(get_db()[COL_SETTINGS].find().sort("key", ASCENDING))
    return jsonify({r["key"]: r["value"] for r in rows})


# Update platform configuration key-value settings (Super Admin only).
@faculty_admin_bp.patch("/admin/settings")
@roles_required(ROLE_SUPER_ADMIN)
def update_settings():
    db = get_db()
    actor = current_db_user()
    data = request.get_json(silent=True) or {}
    now = utcnow()
    for k, v in data.items():
        db[COL_SETTINGS].update_one(
            {"key": str(k)},
            {"$set": {"key": str(k), "value": str(v), "updated_at": now}},
            upsert=True,
        )
    record_audit(actor["id"], "SETTINGS_UPDATE", "platform", "settings", f"Updated keys: {', '.join(data.keys())}")
    invalidate_db_cache(db)
    rows = list(db[COL_SETTINGS].find().sort("key", ASCENDING))
    return jsonify({r["key"]: r["value"] for r in rows})
