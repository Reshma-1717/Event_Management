import math
import re

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from pymongo import ASCENDING, DESCENDING

from ..cache import cache_get, cache_set, invalidate_db_cache
from ..extensions import get_db
from ..models import (
    COL_CATEGORIES,
    COL_DEPARTMENTS,
    COL_EVENT_ORGANIZERS,
    COL_EVENTS,
    COL_FACULTY_COORDS,
    COL_REGISTRATIONS,
    COL_ROLES,
    COL_USERS,
    build_event_lookups,
    next_seq,
    serialize_event,
    utcnow,
)
from ..utils import (
    ADMIN_ROLES,
    FACULTY_AND_ADMIN_ROLES,
    ORGANIZER_AND_UP_ROLES,
    ROLE_FACULTY_COORDINATOR,
    ROLE_STUDENT_ORGANIZER,
    current_db_user,
    notify_user,
    record_audit,
    roles_required,
    slugify,
    user_role_name,
)

events_bp = Blueprint("events", __name__, url_prefix="/api/events")

VALID_STATUSES = {
    "draft",
    "pending_approval",
    "approved",
    "published",
    "registration_open",
    "registration_closed",
    "completed",
    "cancelled",
}
PUBLIC_STATUSES = ["published", "registration_open", "registration_closed", "completed"]

DEPT_KEYWORDS = {
    "CSE": ["CSE", "Computer Science"],
    "CSE-AIML": ["CSE-AIML", "AI & ML", "AIML", "CSM"],
    "CSE-AIDS": ["CSE-AIDS", "AI & DS", "AIDS", "AID"],
    "IT": ["IT", "Information Technology"],
    "CIC": ["CIC", "Cyber", "Blockchain"],
    "CSO": ["CSO", "IoT"],
    "ECE": ["ECE", "Electronics"],
    "EEE": ["EEE", "Electrical"],
    "MECH": ["MECH", "Mechanical"],
    "CIVIL": ["CIVIL", "Civil"],
}


# Decode optional JWT identity when public endpoints adapt visibility by role.
def _optional_user():
    try:
        verify_jwt_in_request(optional=True)
        uid = get_jwt_identity()
        if not uid:
            return None
        doc = get_db()[COL_USERS].find_one({"id": int(uid)})
        if doc:
            doc["role_name"] = user_role_name(doc)
        return doc
    except Exception:
        return None


# Verify whether the current user owns, created, or has faculty/admin authority over an event.
def _can_manage_event(user: dict, event: dict, db) -> bool:
    role_name = user.get("role_name") or user_role_name(user)
    if role_name in ADMIN_ROLES or role_name in FACULTY_AND_ADMIN_ROLES:
        return True
    if event["created_by_id"] == user["id"]:
        return True
    return db[COL_EVENT_ORGANIZERS].find_one({"event_id": event["id"], "user_id": user["id"]}) is not None


# Send pending event approval notifications to all Faculty Coordinator accounts.
def _notify_faculty_approval(db, event: dict, actor_name: str, message: str) -> None:
    fac_role = db[COL_ROLES].find_one({"name": ROLE_FACULTY_COORDINATOR})
    if not fac_role:
        return
    for fac in db[COL_USERS].find({"role_id": fac_role["id"]}):
        notify_user(
            fac["id"],
            f"Approval Requested: {event['title']}",
            message.format(actor=actor_name, title=event["title"]),
            category="approval",
            link="/faculty/approvals",
        )


# Query and filter campus events by search term, department, category, scope, date, and sort order.
@events_bp.get("")
def list_events():
    db = get_db()
    include_all = request.args.get("include_all", "false").lower() == "true"
    role_name = "guest"
    if include_all:
        user = _optional_user()
        role_name = user.get("role_name", "guest") if user else "guest"

    q = (request.args.get("q") or "").strip()
    category_id = request.args.get("category_id", type=int)
    department_id = request.args.get("department_id", type=int)
    scope = (request.args.get("scope") or "").strip()
    participation_type = (request.args.get("participation_type") or "").strip()
    status_filter = (request.args.get("status") or "").strip()
    date_from = (request.args.get("date_from") or "").strip()
    date_to = (request.args.get("date_to") or "").strip()
    featured = request.args.get("featured")
    archive = request.args.get("archive")
    page = max(1, request.args.get("page", default=1, type=int))
    per_page = min(100, max(1, request.args.get("per_page", default=24, type=int)))
    sort_mode = request.args.get("sort", "date_asc")
    allow_all_statuses = bool(include_all and role_name in ORGANIZER_AND_UP_ROLES)

    cache_key = (
        f"events_list:{q}|{category_id}|{department_id}|{scope}|{participation_type}|"
        f"{status_filter}|{date_from}|{date_to}|{featured}|{archive}|{allow_all_statuses}|{page}|{per_page}|{sort_mode}"
    )
    cached_payload = cache_get(db, cache_key)
    if cached_payload is not None:
        resp = jsonify(cached_payload)
        if not allow_all_statuses:
            resp.headers["Cache-Control"] = "public, max-age=15"
        return resp

    and_clauses: list[dict] = []
    if status_filter:
        and_clauses.append({"status": status_filter})
    elif archive == "true":
        and_clauses.append({"status": "completed"})
    elif not allow_all_statuses:
        and_clauses.append({"status": {"$in": PUBLIC_STATUSES}})

    if category_id:
        and_clauses.append({"category_id": category_id})
    if scope:
        and_clauses.append({"scope": scope})
    if department_id:
        dept = db[COL_DEPARTMENTS].find_one({"id": department_id})
        dept_clauses: list[dict] = [{"organizing_department_id": department_id}]
        if dept:
            for kw in DEPT_KEYWORDS.get(dept["code"], [dept["code"]]):
                dept_clauses.append({"participating_branches": {"$regex": re.escape(kw), "$options": "i"}})
        if not scope or scope == "college_wide":
            dept_clauses.append({"organizing_department_id": None})
            dept_clauses.append({"participating_branches": {"$regex": "All Branches", "$options": "i"}})
        and_clauses.append({"$or": dept_clauses})

    if participation_type:
        and_clauses.append({"participation_type": participation_type})
    if featured == "true":
        and_clauses.append({"is_featured": True})
    if date_from:
        and_clauses.append({"event_date": {"$gte": date_from}})
    if date_to:
        and_clauses.append({"event_date": {"$lte": date_to}})
    if q:
        rx = {"$regex": re.escape(q), "$options": "i"}
        and_clauses.append(
            {
                "$or": [
                    {"title": rx},
                    {"description": rx},
                    {"organizing_club": rx},
                    {"venue": rx},
                    {"participating_branches": rx},
                ]
            }
        )

    mongo_filter = {"$and": and_clauses} if and_clauses else {}
    sort_spec = [("created_at", DESCENDING)] if sort_mode == "recent" else [("event_date", ASCENDING), ("id", ASCENDING)]

    lookups = build_event_lookups(db)
    total = db[COL_EVENTS].count_documents(mongo_filter)
    pages = max(1, math.ceil(total / per_page)) if total else 0

    if sort_mode == "trending":
        all_docs = list(db[COL_EVENTS].find(mongo_filter).sort([("event_date", ASCENDING), ("id", ASCENDING)]))
        all_items = [serialize_event(ev, mdb=db, lookups=lookups) for ev in all_docs]
        all_items.sort(key=lambda item: item["seats_booked"], reverse=True)
        items = all_items[(page - 1) * per_page : page * per_page]
    else:
        docs = list(
            db[COL_EVENTS]
            .find(mongo_filter)
            .sort(sort_spec)
            .skip((page - 1) * per_page)
            .limit(per_page)
        )
        items = [serialize_event(ev, mdb=db, lookups=lookups) for ev in docs]

    result = {
        "items": items,
        "total": total,
        "page": page,
        "pages": pages,
        "per_page": per_page,
    }
    cache_set(db, cache_key, result, ttl_seconds=30.0)
    resp = jsonify(result)
    if not allow_all_statuses:
        resp.headers["Cache-Control"] = "public, max-age=15"
    return resp


# Return full details, gallery items, and approval history for a single event.
@events_bp.get("/<int:event_id>")
def get_event(event_id: int):
    db = get_db()
    ev = db[COL_EVENTS].find_one({"id": event_id})
    if not ev:
        return jsonify({"error": "Event not found."}), 404
    return jsonify(serialize_event(ev, include_details=True, mdb=db))


# Create a new event proposal or published event and assign initial organizer/faculty coordinators.
@events_bp.post("")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def create_event():
    db = get_db()
    user = current_db_user()
    data = request.get_json(silent=True) or {}

    title = (data.get("title") or "").strip()
    description = (data.get("description") or "").strip()
    event_date = (data.get("event_date") or "").strip()
    start_time = (data.get("start_time") or "").strip()
    end_time = (data.get("end_time") or "").strip()
    venue = (data.get("venue") or "").strip()
    category_id = data.get("category_id")

    if len(title) < 3 or len(description) < 10 or not event_date or not start_time or not end_time or not venue:
        return jsonify({"error": "Title, description, date, times, and venue are required."}), 400
    if not category_id or not db[COL_CATEGORIES].find_one({"id": int(category_id)}):
        return jsonify({"error": "Valid event category is required."}), 400

    dept_id = data.get("organizing_department_id")
    if dept_id and not db[COL_DEPARTMENTS].find_one({"id": int(dept_id)}):
        return jsonify({"error": "Selected organizing department does not exist."}), 400

    capacity = int(data.get("capacity") or 100)
    if capacity < 1:
        return jsonify({"error": "Capacity must be at least 1."}), 400

    requested_status = (data.get("status") or "draft").strip()
    role_name = user.get("role_name", "")
    if role_name == ROLE_STUDENT_ORGANIZER and requested_status in ("approved", "published", "registration_open"):
        requested_status = "pending_approval"
    elif requested_status not in VALID_STATUSES:
        requested_status = "draft"

    base_slug = slugify(title)
    slug = base_slug
    counter = 1
    while db[COL_EVENTS].find_one({"slug": slug}):
        counter += 1
        slug = f"{base_slug}-{counter}"

    now = utcnow()
    ev = {
        "id": next_seq(COL_EVENTS, db),
        "title": title,
        "slug": slug,
        "description": description,
        "banner_url": (data.get("banner_url") or "/assets/campus-aerial.jpg").strip(),
        "category_id": int(category_id),
        "organizing_department_id": int(dept_id) if dept_id else None,
        "participating_branches": (data.get("participating_branches") or "All Branches").strip(),
        "scope": (data.get("scope") or "college_wide").strip(),
        "organizing_club": (data.get("organizing_club") or "VVITU Student Chapter").strip(),
        "event_date": event_date,
        "start_time": start_time,
        "end_time": end_time,
        "venue": venue,
        "reg_start_date": (data.get("reg_start_date") or "").strip(),
        "reg_end_date": (data.get("reg_end_date") or "").strip(),
        "capacity": capacity,
        "participation_type": (data.get("participation_type") or "individual").strip(),
        "team_min_size": int(data.get("team_min_size") or 1),
        "team_max_size": int(data.get("team_max_size") or 1),
        "fee": 0.0,
        "contact_info": (data.get("contact_info") or user["email"]).strip(),
        "rules": (data.get("rules") or "").strip(),
        "eligibility": (data.get("eligibility") or "Open to VVITU students").strip(),
        "status": requested_status,
        "is_featured": bool(data.get("is_featured", False)) if role_name in ADMIN_ROLES else False,
        "highlights": "",
        "winners_summary": "",
        "created_by_id": user["id"],
        "created_at": now,
        "updated_at": now,
    }
    db[COL_EVENTS].insert_one(ev)
    db[COL_EVENT_ORGANIZERS].insert_one(
        {
            "id": next_seq(COL_EVENT_ORGANIZERS, db),
            "event_id": ev["id"],
            "user_id": user["id"],
            "designation": "Primary Organizer",
        }
    )

    faculty_id = data.get("faculty_coordinator_id")
    if faculty_id:
        fac = db[COL_USERS].find_one({"id": int(faculty_id)})
        if fac:
            db[COL_FACULTY_COORDS].insert_one(
                {
                    "id": next_seq(COL_FACULTY_COORDS, db),
                    "event_id": ev["id"],
                    "user_id": fac["id"],
                    "department_id": ev["organizing_department_id"],
                }
            )

    if requested_status == "pending_approval":
        _notify_faculty_approval(db, ev, user["full_name"], "{actor} submitted a new event proposal for review.")

    invalidate_db_cache(db)
    record_audit(user["id"], "EVENT_CREATE", "event", ev["id"], f"Created event '{ev['title']}' ({ev['status']})")
    return jsonify(serialize_event(ev, include_details=True, mdb=db)), 201


# Update editable fields on an existing event and notify registered participants if schedule changes.
@events_bp.patch("/<int:event_id>")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def update_event(event_id: int):
    db = get_db()
    user = current_db_user()
    ev = db[COL_EVENTS].find_one({"id": event_id})
    if not ev:
        return jsonify({"error": "Event not found."}), 404
    if not _can_manage_event(user, ev, db):
        return jsonify({"error": "You can only modify events assigned to you."}), 403

    data = request.get_json(silent=True) or {}
    updates: dict = {"fee": 0.0, "updated_at": utcnow()}
    editable_fields = (
        "title",
        "description",
        "banner_url",
        "participating_branches",
        "scope",
        "organizing_club",
        "event_date",
        "start_time",
        "end_time",
        "venue",
        "reg_start_date",
        "reg_end_date",
        "participation_type",
        "contact_info",
        "rules",
        "eligibility",
        "highlights",
        "winners_summary",
    )
    for field in editable_fields:
        if field in data:
            updates[field] = (data.get(field) or "").strip()

    if "category_id" in data and data["category_id"]:
        updates["category_id"] = int(data["category_id"])
    if "organizing_department_id" in data:
        updates["organizing_department_id"] = int(data["organizing_department_id"]) if data["organizing_department_id"] else None
    if "capacity" in data:
        updates["capacity"] = max(1, int(data["capacity"]))
    if "team_min_size" in data:
        updates["team_min_size"] = max(1, int(data["team_min_size"]))
    if "team_max_size" in data:
        updates["team_max_size"] = max(1, int(data["team_max_size"]))
    if "is_featured" in data and user.get("role_name") in ADMIN_ROLES:
        updates["is_featured"] = bool(data["is_featured"])

    db[COL_EVENTS].update_one({"id": event_id}, {"$set": updates})
    ev.update(updates)

    if any(k in data for k in ("event_date", "start_time", "end_time", "venue")):
        for reg in db[COL_REGISTRATIONS].find({"event_id": event_id, "status": "confirmed"}):
            notify_user(
                reg["user_id"],
                f"Schedule Update: {ev['title']}",
                f"Updated schedule: {ev['event_date']} ({ev['start_time']}-{ev['end_time']}) at {ev['venue']}.",
                category="schedule",
                link=f"/events/{ev['id']}",
            )

    invalidate_db_cache(db)
    record_audit(user["id"], "EVENT_UPDATE", "event", ev["id"], f"Updated event '{ev['title']}'")
    return jsonify(serialize_event(ev, include_details=True, mdb=db))


# Transition a draft event to pending_approval and alert Faculty Coordinators.
@events_bp.post("/<int:event_id>/submit-approval")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def submit_for_approval(event_id: int):
    db = get_db()
    user = current_db_user()
    ev = db[COL_EVENTS].find_one({"id": event_id})
    if not ev:
        return jsonify({"error": "Event not found."}), 404
    if not _can_manage_event(user, ev, db):
        return jsonify({"error": "Not authorized for this event."}), 403

    db[COL_EVENTS].update_one({"id": event_id}, {"$set": {"status": "pending_approval", "updated_at": utcnow()}})
    ev["status"] = "pending_approval"
    invalidate_db_cache(db)
    _notify_faculty_approval(db, ev, user["full_name"], "{actor} requested approval to publish '{title}'.")
    record_audit(user["id"], "EVENT_SUBMIT_APPROVAL", "event", ev["id"], "Submitted for faculty approval")
    return jsonify(serialize_event(ev, mdb=db))


# Update an event lifecycle status (published, registration_open, completed, cancelled) with permission checks.
@events_bp.post("/<int:event_id>/status")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def change_event_status(event_id: int):
    db = get_db()
    user = current_db_user()
    ev = db[COL_EVENTS].find_one({"id": event_id})
    if not ev:
        return jsonify({"error": "Event not found."}), 404
    if not _can_manage_event(user, ev, db):
        return jsonify({"error": "Not authorized for this event."}), 403

    data = request.get_json(silent=True) or {}
    new_status = (data.get("status") or "").strip()
    if new_status not in VALID_STATUSES:
        return jsonify({"error": "Invalid event status."}), 400

    role_name = user.get("role_name", "")
    if role_name == ROLE_STUDENT_ORGANIZER and new_status in ("published", "registration_open") and ev["status"] not in ("approved", "published", "registration_open", "registration_closed"):
        return jsonify({"error": "Event must be approved by a Faculty Coordinator or Admin before publishing."}), 403

    db[COL_EVENTS].update_one({"id": event_id}, {"$set": {"status": new_status, "updated_at": utcnow()}})
    ev["status"] = new_status
    if new_status == "cancelled":
        for reg in db[COL_REGISTRATIONS].find({"event_id": event_id, "status": "confirmed"}):
            notify_user(
                reg["user_id"],
                f"Event Cancelled: {ev['title']}",
                f"We regret to inform you that '{ev['title']}' scheduled for {ev['event_date']} has been cancelled.",
                category="cancellation",
                link=f"/events/{ev['id']}",
            )

    invalidate_db_cache(db)
    record_audit(user["id"], "EVENT_STATUS_CHANGE", "event", ev["id"], f"Status changed to {new_status}")
    return jsonify(serialize_event(ev, mdb=db))
