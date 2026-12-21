from datetime import datetime, timezone
from typing import Any, Optional

from pymongo import ASCENDING, DESCENDING, ReturnDocument
from pymongo.database import Database

from .cache import cache_get, cache_set
from .extensions import get_db

COL_ROLES = "roles"
COL_DEPARTMENTS = "departments"
COL_BRANCHES = "branches"
COL_USERS = "users"
COL_CATEGORIES = "event_categories"
COL_EVENTS = "events"
COL_EVENT_ORGANIZERS = "event_organizers"
COL_FACULTY_COORDS = "faculty_coordinators"
COL_TEAMS = "teams"
COL_TEAM_MEMBERS = "team_members"
COL_REGISTRATIONS = "event_registrations"
COL_ATTENDANCE = "attendance"
COL_NOTIFICATIONS = "notifications"
COL_GALLERIES = "event_galleries"
COL_APPROVALS = "approvals"
COL_AUDIT_LOGS = "audit_logs"
COL_SETTINGS = "platform_settings"
COL_COUNTERS = "_counters"


# Return the current timezone-aware UTC datetime.
def utcnow() -> datetime:
    """Return current timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


# Normalize naive or timezone-aware datetime values into UTC.
def to_utc(dt: Optional[datetime]) -> Optional[datetime]:
    """Normalize a datetime value to timezone-aware UTC."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


# Convert a datetime or value into an ISO-8601 formatted string.
def iso_str(val: Any) -> Optional[str]:
    """Convert a datetime or ISO string to an ISO-8601 string."""
    if val is None:
        return None
    if isinstance(val, datetime):
        return to_utc(val).isoformat()
    return str(val)


# Generate the next auto-increment integer ID for a MongoDB collection using atomic _counters.
def next_seq(name: str, mdb: Optional[Database] = None) -> int:
    """Atomically increment and return an integer ID sequence for a MongoDB collection."""
    db = mdb if mdb is not None else get_db()
    doc = db[COL_COUNTERS].find_one_and_update(
        {"_id": name},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return int(doc["seq"])


# Create unique and query-lookup indexes across all 18 VVITU MongoDB collections.
def ensure_indexes(mdb: Optional[Database] = None) -> None:
    """Create MongoDB collection indexes for unique keys and query performance."""
    db = mdb if mdb is not None else get_db()
    db[COL_ROLES].create_index([("id", ASCENDING)], unique=True)
    db[COL_ROLES].create_index([("name", ASCENDING)], unique=True)

    db[COL_DEPARTMENTS].create_index([("id", ASCENDING)], unique=True)
    db[COL_DEPARTMENTS].create_index([("code", ASCENDING)], unique=True)
    db[COL_DEPARTMENTS].create_index([("name", ASCENDING)], unique=True)

    db[COL_BRANCHES].create_index([("id", ASCENDING)], unique=True)
    db[COL_BRANCHES].create_index([("code", ASCENDING)], unique=True)
    db[COL_BRANCHES].create_index([("department_id", ASCENDING)])

    db[COL_USERS].create_index([("id", ASCENDING)], unique=True)
    db[COL_USERS].create_index([("email", ASCENDING)], unique=True)
    db[COL_USERS].create_index([("role_id", ASCENDING)])

    db[COL_CATEGORIES].create_index([("id", ASCENDING)], unique=True)
    db[COL_CATEGORIES].create_index([("name", ASCENDING)], unique=True)
    db[COL_CATEGORIES].create_index([("slug", ASCENDING)], unique=True)

    db[COL_EVENTS].create_index([("id", ASCENDING)], unique=True)
    db[COL_EVENTS].create_index([("slug", ASCENDING)], unique=True)
    db[COL_EVENTS].create_index([("status", ASCENDING)])
    db[COL_EVENTS].create_index([("event_date", ASCENDING)])
    db[COL_EVENTS].create_index([("organizing_department_id", ASCENDING)])
    db[COL_EVENTS].create_index([("category_id", ASCENDING)])

    db[COL_EVENT_ORGANIZERS].create_index([("id", ASCENDING)], unique=True)
    db[COL_EVENT_ORGANIZERS].create_index([("event_id", ASCENDING), ("user_id", ASCENDING)], unique=True)

    db[COL_FACULTY_COORDS].create_index([("id", ASCENDING)], unique=True)
    db[COL_FACULTY_COORDS].create_index([("event_id", ASCENDING), ("user_id", ASCENDING)], unique=True)

    db[COL_TEAMS].create_index([("id", ASCENDING)], unique=True)
    db[COL_TEAMS].create_index([("team_code", ASCENDING)], unique=True)
    db[COL_TEAMS].create_index([("event_id", ASCENDING)])
    db[COL_TEAMS].create_index([("leader_id", ASCENDING)])

    db[COL_TEAM_MEMBERS].create_index([("id", ASCENDING)], unique=True)
    db[COL_TEAM_MEMBERS].create_index([("team_id", ASCENDING)])
    db[COL_TEAM_MEMBERS].create_index([("user_id", ASCENDING)])

    db[COL_REGISTRATIONS].create_index([("id", ASCENDING)], unique=True)
    db[COL_REGISTRATIONS].create_index([("registration_code", ASCENDING)], unique=True)
    db[COL_REGISTRATIONS].create_index([("qr_payload", ASCENDING)], unique=True)
    db[COL_REGISTRATIONS].create_index([("event_id", ASCENDING), ("user_id", ASCENDING)], unique=True)

    db[COL_ATTENDANCE].create_index([("id", ASCENDING)], unique=True)
    db[COL_ATTENDANCE].create_index([("registration_id", ASCENDING)], unique=True)
    db[COL_ATTENDANCE].create_index([("event_id", ASCENDING)])

    db[COL_NOTIFICATIONS].create_index([("id", ASCENDING)], unique=True)
    db[COL_NOTIFICATIONS].create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])

    db[COL_GALLERIES].create_index([("id", ASCENDING)], unique=True)
    db[COL_GALLERIES].create_index([("event_id", ASCENDING)])

    db[COL_APPROVALS].create_index([("id", ASCENDING)], unique=True)
    db[COL_APPROVALS].create_index([("event_id", ASCENDING)])

    db[COL_AUDIT_LOGS].create_index([("id", ASCENDING)], unique=True)
    db[COL_AUDIT_LOGS].create_index([("created_at", DESCENDING), ("id", DESCENDING)])

    db[COL_SETTINGS].create_index([("key", ASCENDING)], unique=True)


# Load all documents from a MongoDB collection keyed by their integer ID.
def id_map(collection_name: str, mdb: Optional[Database] = None) -> dict[int, dict]:
    """Load a collection into an integer ID lookup dictionary."""
    db = mdb if mdb is not None else get_db()
    return {doc["id"]: doc for doc in db[collection_name].find()}


# Format a role document into the public API response shape.
def serialize_role(doc: dict) -> dict:
    return {
        "id": doc["id"],
        "name": doc["name"],
        "label": doc["label"],
        "description": doc.get("description", ""),
    }


# Format a degree branch document into the public API response shape.
def serialize_branch(doc: dict) -> dict:
    return {
        "id": doc["id"],
        "department_id": doc["department_id"],
        "code": doc["code"],
        "name": doc["name"],
        "is_active": doc.get("is_active", True),
    }


# Format a department document along with its nested branch records.
def serialize_department(doc: dict, branches: Optional[list[dict]] = None, mdb: Optional[Database] = None) -> dict:
    db = mdb if mdb is not None else get_db()
    if branches is None:
        branches = list(db[COL_BRANCHES].find({"department_id": doc["id"]}).sort("id", ASCENDING))
    return {
        "id": doc["id"],
        "code": doc["code"],
        "name": doc["name"],
        "hod_name": doc.get("hod_name", ""),
        "chapter_name": doc.get("chapter_name", ""),
        "flagship_fest": doc.get("flagship_fest", ""),
        "is_active": doc.get("is_active", True),
        "branches": [serialize_branch(b) for b in branches],
    }


# Format a user document with resolved role, department, and branch labels (excluding secrets).
def serialize_user(
    doc: dict,
    role_map: Optional[dict[int, dict]] = None,
    dept_map: Optional[dict[int, dict]] = None,
    branch_map: Optional[dict[int, dict]] = None,
    mdb: Optional[Database] = None,
) -> dict:
    db = mdb if mdb is not None else get_db()
    role = role_map.get(doc.get("role_id")) if role_map is not None else db[COL_ROLES].find_one({"id": doc.get("role_id")})
    dept_id = doc.get("department_id")
    dept = (
        dept_map.get(dept_id)
        if (dept_map is not None and dept_id is not None)
        else (db[COL_DEPARTMENTS].find_one({"id": dept_id}) if dept_id is not None else None)
    )
    branch_id = doc.get("branch_id")
    branch = (
        branch_map.get(branch_id)
        if (branch_map is not None and branch_id is not None)
        else (db[COL_BRANCHES].find_one({"id": branch_id}) if branch_id is not None else None)
    )
    return {
        "id": doc["id"],
        "full_name": doc["full_name"],
        "email": doc["email"],
        "role": role["name"] if role else "student",
        "role_label": role["label"] if role else "Student / Participant",
        "department_id": dept_id,
        "department_code": dept["code"] if dept else None,
        "department_name": dept["name"] if dept else None,
        "branch_id": branch_id,
        "branch_name": branch["name"] if branch else None,
        "academic_year": doc.get("academic_year", ""),
        "section": doc.get("section", ""),
        "student_id": doc.get("student_id", ""),
        "phone": doc.get("phone", ""),
        "is_active": doc.get("is_active", True),
        "created_at": iso_str(doc.get("created_at")),
    }


# Format an event category document into the API response dictionary.
def serialize_category(doc: dict) -> dict:
    return {"id": doc["id"], "name": doc["name"], "slug": doc["slug"]}


# Format an event gallery photo document with its event title and department code.
def serialize_gallery(
    doc: dict,
    event_map: Optional[dict[int, dict]] = None,
    dept_map: Optional[dict[int, dict]] = None,
    mdb: Optional[Database] = None,
) -> dict:
    db = mdb if mdb is not None else get_db()
    ev = event_map.get(doc["event_id"]) if event_map is not None else db[COL_EVENTS].find_one({"id": doc["event_id"]})
    dept_id = ev.get("organizing_department_id") if ev else None
    dept = (
        dept_map.get(dept_id)
        if (dept_map is not None and dept_id is not None)
        else (db[COL_DEPARTMENTS].find_one({"id": dept_id}) if dept_id is not None else None)
    )
    return {
        "id": doc["id"],
        "event_id": doc["event_id"],
        "event_title": ev["title"] if ev else "",
        "department_code": dept["code"] if dept else "ALL",
        "title": doc["title"],
        "image_url": doc["image_url"],
        "caption": doc.get("caption", ""),
        "created_at": iso_str(doc.get("created_at")),
    }


# Format a faculty approval decision record with reviewer display name.
def serialize_approval(
    doc: dict,
    user_map: Optional[dict[int, dict]] = None,
    mdb: Optional[Database] = None,
) -> dict:
    db = mdb if mdb is not None else get_db()
    rev_id = doc.get("reviewer_id")
    rev = (
        user_map.get(rev_id)
        if (user_map is not None and rev_id is not None)
        else (db[COL_USERS].find_one({"id": rev_id}) if rev_id is not None else None)
    )
    return {
        "id": doc["id"],
        "event_id": doc["event_id"],
        "reviewer_name": rev["full_name"] if rev else "",
        "decision": doc["decision"],
        "remarks": doc.get("remarks", ""),
        "decided_at": iso_str(doc.get("decided_at")),
    }


# Batch-load categories, departments, users, organizers, and seat bookings for fast event serialization.
def build_event_lookups(mdb: Optional[Database] = None) -> dict[str, Any]:
    """Preload lookup maps for fast event list serialization."""
    db = mdb if mdb is not None else get_db()
    cached = cache_get(db, "event_lookups")
    if cached is not None:
        return cached

    cat_map = id_map(COL_CATEGORIES, db)
    dept_map = id_map(COL_DEPARTMENTS, db)
    user_map = {doc["id"]: doc for doc in db[COL_USERS].find({}, {"id": 1, "full_name": 1, "email": 1})}

    org_by_event: dict[int, list[dict]] = {}
    for o in db[COL_EVENT_ORGANIZERS].find().sort("id", ASCENDING):
        org_by_event.setdefault(o["event_id"], []).append(o)

    fac_by_event: dict[int, list[dict]] = {}
    for f in db[COL_FACULTY_COORDS].find().sort("id", ASCENDING):
        fac_by_event.setdefault(f["event_id"], []).append(f)

    seats_by_event: dict[int, int] = {}
    for r in db[COL_REGISTRATIONS].find({"status": "confirmed"}, {"event_id": 1, "participant_count": 1}):
        eid = r["event_id"]
        seats_by_event[eid] = seats_by_event.get(eid, 0) + (r.get("participant_count") or 1)

    result = {
        "cat_map": cat_map,
        "dept_map": dept_map,
        "user_map": user_map,
        "org_by_event": org_by_event,
        "fac_by_event": fac_by_event,
        "seats_by_event": seats_by_event,
    }
    return cache_set(db, "event_lookups", result, ttl_seconds=45.0)


# Format an event document with computed remaining seats, coordinators, and optional gallery/approvals.
def serialize_event(
    doc: dict,
    include_details: bool = False,
    mdb: Optional[Database] = None,
    lookups: Optional[dict[str, Any]] = None,
) -> dict:
    db = mdb if mdb is not None else get_db()
    lk = lookups or build_event_lookups(db)
    cat = lk["cat_map"].get(doc.get("category_id"))
    dept_id = doc.get("organizing_department_id")
    dept = lk["dept_map"].get(dept_id) if dept_id is not None else None
    user_map = lk["user_map"]

    eid = doc["id"]
    booked_count = lk["seats_by_event"].get(eid, 0)
    capacity = doc.get("capacity", 100)

    organizers = []
    for o in lk["org_by_event"].get(eid, []):
        u = user_map.get(o["user_id"])
        organizers.append(
            {
                "id": o["id"],
                "event_id": o["event_id"],
                "user_id": o["user_id"],
                "full_name": u["full_name"] if u else "",
                "email": u["email"] if u else "",
                "designation": o.get("designation", "Student Coordinator"),
            }
        )

    faculty_coordinators = []
    for f in lk["fac_by_event"].get(eid, []):
        u = user_map.get(f["user_id"])
        faculty_coordinators.append(
            {
                "id": f["id"],
                "event_id": f["event_id"],
                "user_id": f["user_id"],
                "full_name": u["full_name"] if u else "",
                "email": u["email"] if u else "",
            }
        )

    data = {
        "id": eid,
        "title": doc["title"],
        "slug": doc["slug"],
        "description": doc["description"],
        "banner_url": doc.get("banner_url", "/assets/campus-aerial.jpg"),
        "category_id": doc["category_id"],
        "category_name": cat["name"] if cat else "",
        "organizing_department_id": dept_id,
        "department_code": dept["code"] if dept else "ALL",
        "department_name": dept["name"] if dept else "College-Wide",
        "participating_branches": doc.get("participating_branches", "All Branches"),
        "scope": doc.get("scope", "college_wide"),
        "organizing_club": doc.get("organizing_club", "Student Activity Council (SAC)"),
        "event_date": doc["event_date"],
        "start_time": doc["start_time"],
        "end_time": doc["end_time"],
        "venue": doc["venue"],
        "reg_start_date": doc.get("reg_start_date", ""),
        "reg_end_date": doc.get("reg_end_date", ""),
        "capacity": capacity,
        "seats_booked": booked_count,
        "seats_remaining": max(0, capacity - booked_count),
        "participation_type": doc.get("participation_type", "individual"),
        "team_min_size": doc.get("team_min_size", 1),
        "team_max_size": doc.get("team_max_size", 1),
        "fee": float(doc.get("fee", 0.0)),
        "contact_info": doc.get("contact_info", ""),
        "rules": doc.get("rules", ""),
        "eligibility": doc.get("eligibility", "Open to VVITU students"),
        "status": doc.get("status", "draft"),
        "is_featured": bool(doc.get("is_featured", False)),
        "highlights": doc.get("highlights", ""),
        "winners_summary": doc.get("winners_summary", ""),
        "created_by_id": doc["created_by_id"],
        "organizers": organizers,
        "faculty_coordinators": faculty_coordinators,
        "created_at": iso_str(doc.get("created_at")),
    }
    if include_details:
        galleries = list(db[COL_GALLERIES].find({"event_id": eid}).sort("id", ASCENDING))
        approvals = list(db[COL_APPROVALS].find({"event_id": eid}).sort("id", ASCENDING))
        ev_map = {eid: doc}
        data["gallery"] = [serialize_gallery(g, ev_map, lk["dept_map"], db) for g in galleries]
        data["approvals"] = [serialize_approval(a, user_map, db) for a in approvals]
    return data


# Format a team member document into the API response dictionary.
def serialize_team_member(doc: dict) -> dict:
    return {
        "id": doc["id"],
        "team_id": doc["team_id"],
        "user_id": doc.get("user_id"),
        "member_name": doc["member_name"],
        "member_email": doc["member_email"],
        "student_id": doc.get("student_id", ""),
        "role_in_team": doc.get("role_in_team", "Member"),
    }


# Format a student team document along with event title, leader name, and member list.
def serialize_team(
    doc: dict,
    event_map: Optional[dict[int, dict]] = None,
    user_map: Optional[dict[int, dict]] = None,
    members_by_team: Optional[dict[int, list[dict]]] = None,
    mdb: Optional[Database] = None,
) -> dict:
    db = mdb if mdb is not None else get_db()
    ev = event_map.get(doc["event_id"]) if event_map is not None else db[COL_EVENTS].find_one({"id": doc["event_id"]})
    leader = user_map.get(doc["leader_id"]) if user_map is not None else db[COL_USERS].find_one({"id": doc["leader_id"]})
    members = (
        members_by_team.get(doc["id"], [])
        if members_by_team is not None
        else list(db[COL_TEAM_MEMBERS].find({"team_id": doc["id"]}).sort("id", ASCENDING))
    )
    return {
        "id": doc["id"],
        "event_id": doc["event_id"],
        "event_title": ev["title"] if ev else "",
        "name": doc["name"],
        "leader_id": doc["leader_id"],
        "leader_name": leader["full_name"] if leader else "",
        "team_code": doc["team_code"],
        "members": [serialize_team_member(m) for m in members],
        "created_at": iso_str(doc.get("created_at")),
    }


# Format an event registration document with event info, participant info, team, and attendance status.
def serialize_registration(
    doc: dict,
    event_map: Optional[dict[int, dict]] = None,
    user_map: Optional[dict[int, dict]] = None,
    dept_map: Optional[dict[int, dict]] = None,
    team_map: Optional[dict[int, dict]] = None,
    att_by_reg: Optional[dict[int, dict]] = None,
    mdb: Optional[Database] = None,
) -> dict:
    db = mdb if mdb is not None else get_db()
    ev = event_map.get(doc["event_id"]) if event_map is not None else db[COL_EVENTS].find_one({"id": doc["event_id"]})
    user = user_map.get(doc["user_id"]) if user_map is not None else db[COL_USERS].find_one({"id": doc["user_id"]})

    ev_dept_id = ev.get("organizing_department_id") if ev else None
    ev_dept = (
        dept_map.get(ev_dept_id)
        if (dept_map is not None and ev_dept_id is not None)
        else (db[COL_DEPARTMENTS].find_one({"id": ev_dept_id}) if ev_dept_id is not None else None)
    )
    u_dept_id = user.get("department_id") if user else None
    u_dept = (
        dept_map.get(u_dept_id)
        if (dept_map is not None and u_dept_id is not None)
        else (db[COL_DEPARTMENTS].find_one({"id": u_dept_id}) if u_dept_id is not None else None)
    )

    t_id = doc.get("team_id")
    team = (
        team_map.get(t_id)
        if (team_map is not None and t_id is not None)
        else (db[COL_TEAMS].find_one({"id": t_id}) if t_id is not None else None)
    )
    att = (
        att_by_reg.get(doc["id"])
        if att_by_reg is not None
        else db[COL_ATTENDANCE].find_one({"registration_id": doc["id"]})
    )

    return {
        "id": doc["id"],
        "registration_code": doc["registration_code"],
        "event_id": doc["event_id"],
        "event_title": ev["title"] if ev else "",
        "event_date": ev["event_date"] if ev else "",
        "event_venue": ev["venue"] if ev else "",
        "event_status": ev["status"] if ev else "",
        "department_code": ev_dept["code"] if ev_dept else "ALL",
        "user_id": doc["user_id"],
        "user_name": user["full_name"] if user else "",
        "user_email": user["email"] if user else "",
        "student_id": user.get("student_id", "") if user else "",
        "user_department": u_dept["code"] if u_dept else "",
        "team_id": t_id,
        "team_name": team["name"] if team else None,
        "qr_payload": doc["qr_payload"],
        "qr_image_base64": doc["qr_image_base64"],
        "participant_count": doc.get("participant_count", 1),
        "status": doc.get("status", "confirmed"),
        "notes": doc.get("notes", ""),
        "attended": att is not None,
        "attended_at": iso_str(att.get("marked_at")) if att else None,
        "registered_at": iso_str(doc.get("registered_at")),
    }


# Format a checked-in attendance record with student and verifier details.
def serialize_attendance(
    doc: dict,
    reg_map: Optional[dict[int, dict]] = None,
    user_map: Optional[dict[int, dict]] = None,
    mdb: Optional[Database] = None,
) -> dict:
    db = mdb if mdb is not None else get_db()
    reg = reg_map.get(doc["registration_id"]) if reg_map is not None else db[COL_REGISTRATIONS].find_one({"id": doc["registration_id"]})
    u = user_map.get(doc["user_id"]) if user_map is not None else db[COL_USERS].find_one({"id": doc["user_id"]})
    m_id = doc.get("marked_by_id")
    marker = (
        user_map.get(m_id)
        if (user_map is not None and m_id is not None)
        else (db[COL_USERS].find_one({"id": m_id}) if m_id is not None else None)
    )
    return {
        "id": doc["id"],
        "registration_id": doc["registration_id"],
        "registration_code": reg["registration_code"] if reg else "",
        "event_id": doc["event_id"],
        "user_id": doc["user_id"],
        "user_name": u["full_name"] if u else "",
        "student_id": u.get("student_id", "") if u else "",
        "marked_by": marker["full_name"] if marker else "",
        "marked_at": iso_str(doc.get("marked_at")),
    }


# Format an in-app notification document into the API response dictionary.
def serialize_notification(doc: dict) -> dict:
    return {
        "id": doc["id"],
        "user_id": doc["user_id"],
        "title": doc["title"],
        "message": doc["message"],
        "category": doc.get("category", "general"),
        "link": doc.get("link", ""),
        "is_read": bool(doc.get("is_read", False)),
        "created_at": iso_str(doc.get("created_at")),
    }


# Format an audit log entry with resolved actor name and email.
def serialize_audit(
    doc: dict,
    user_map: Optional[dict[int, dict]] = None,
    mdb: Optional[Database] = None,
) -> dict:
    db = mdb if mdb is not None else get_db()
    actor_id = doc.get("actor_id")
    actor = (
        user_map.get(actor_id)
        if (user_map is not None and actor_id is not None)
        else (db[COL_USERS].find_one({"id": actor_id}) if actor_id is not None else None)
    )
    return {
        "id": doc["id"],
        "actor_id": actor_id,
        "actor_name": actor["full_name"] if actor else "System",
        "actor_email": actor["email"] if actor else "",
        "action": doc["action"],
        "entity_type": doc["entity_type"],
        "entity_id": doc.get("entity_id", ""),
        "details": doc.get("details", ""),
        "ip_address": doc.get("ip_address", ""),
        "created_at": iso_str(doc.get("created_at")),
    }
