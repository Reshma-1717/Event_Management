from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from sqlalchemy import or_

from ..extensions import db
from ..models import (
    Department,
    Event,
    EventCategory,
    EventOrganizer,
    FacultyCoordinator,
    User,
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
PUBLIC_STATUSES = {"published", "registration_open", "registration_closed", "completed"}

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


def _optional_user():
    try:
        verify_jwt_in_request(optional=True)
        uid = get_jwt_identity()
        return db.session.get(User, int(uid)) if uid else None
    except Exception:
        return None


def _can_manage_event(user: User, event: Event) -> bool:
    role_name = user.role.name if user.role else ""
    if role_name in ADMIN_ROLES or role_name in FACULTY_AND_ADMIN_ROLES:
        return True
    if event.created_by_id == user.id:
        return True
    return any(o.user_id == user.id for o in event.organizers)


@events_bp.get("")
def list_events():
    user = _optional_user()
    role_name = user.role.name if user and user.role else "guest"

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
    include_all = request.args.get("include_all", "false").lower() == "true"
    page = max(1, request.args.get("page", default=1, type=int))
    per_page = min(100, max(1, request.args.get("per_page", default=24, type=int)))

    query = Event.query
    if status_filter:
        query = query.filter(Event.status == status_filter)
    elif archive == "true":
        query = query.filter(Event.status == "completed")
    elif not (include_all and role_name in ORGANIZER_AND_UP_ROLES):
        query = query.filter(Event.status.in_(PUBLIC_STATUSES))

    if category_id:
        query = query.filter(Event.category_id == category_id)
    if scope:
        query = query.filter(Event.scope == scope)
    if department_id:
        dept = db.session.get(Department, department_id)
        dept_clauses = [Event.organizing_department_id == department_id]
        if dept:
            for kw in DEPT_KEYWORDS.get(dept.code, [dept.code]):
                dept_clauses.append(Event.participating_branches.ilike(f"%{kw}%"))
        if not scope or scope == "college_wide":
            dept_clauses.append(Event.organizing_department_id.is_(None))
            dept_clauses.append(Event.participating_branches.ilike("%All Branches%"))
        query = query.filter(or_(*dept_clauses))

    if participation_type:
        query = query.filter(Event.participation_type == participation_type)
    if featured == "true":
        query = query.filter(Event.is_featured.is_(True))
    if date_from:
        query = query.filter(Event.event_date >= date_from)
    if date_to:
        query = query.filter(Event.event_date <= date_to)
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(
                Event.title.ilike(like),
                Event.description.ilike(like),
                Event.organizing_club.ilike(like),
                Event.venue.ilike(like),
                Event.participating_branches.ilike(like),
            )
        )

    sort_mode = request.args.get("sort", "date_asc")
    if sort_mode == "recent":
        query = query.order_by(Event.created_at.desc())
    else:
        query = query.order_by(Event.event_date.asc(), Event.id.asc())

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    items = [ev.to_dict() for ev in pagination.items]
    if sort_mode == "trending":
        items.sort(key=lambda item: item["seats_booked"], reverse=True)

    return jsonify(
        {
            "items": items,
            "total": pagination.total,
            "page": pagination.page,
            "pages": pagination.pages,
            "per_page": pagination.per_page,
        }
    )


@events_bp.get("/<int:event_id>")
def get_event(event_id: int):
    ev = db.session.get(Event, event_id)
    if not ev:
        return jsonify({"error": "Event not found."}), 404
    return jsonify(ev.to_dict(include_details=True))


@events_bp.post("")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def create_event():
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
    if not category_id or not db.session.get(EventCategory, int(category_id)):
        return jsonify({"error": "Valid event category is required."}), 400

    dept_id = data.get("organizing_department_id")
    if dept_id and not db.session.get(Department, int(dept_id)):
        return jsonify({"error": "Selected organizing department does not exist."}), 400

    capacity = int(data.get("capacity") or 100)
    if capacity < 1:
        return jsonify({"error": "Capacity must be at least 1."}), 400

    requested_status = (data.get("status") or "draft").strip()
    role_name = user.role.name if user.role else ""
    if role_name == ROLE_STUDENT_ORGANIZER and requested_status in ("approved", "published", "registration_open"):
        requested_status = "pending_approval"
    elif requested_status not in VALID_STATUSES:
        requested_status = "draft"

    base_slug = slugify(title)
    slug = base_slug
    counter = 1
    while Event.query.filter_by(slug=slug).first():
        counter += 1
        slug = f"{base_slug}-{counter}"

    ev = Event(
        title=title,
        slug=slug,
        description=description,
        banner_url=(data.get("banner_url") or "/assets/campus-aerial.jpg").strip(),
        category_id=int(category_id),
        organizing_department_id=int(dept_id) if dept_id else None,
        participating_branches=(data.get("participating_branches") or "All Branches").strip(),
        scope=(data.get("scope") or "college_wide").strip(),
        organizing_club=(data.get("organizing_club") or "VVITU Student Chapter").strip(),
        event_date=event_date,
        start_time=start_time,
        end_time=end_time,
        venue=venue,
        reg_start_date=(data.get("reg_start_date") or "").strip(),
        reg_end_date=(data.get("reg_end_date") or "").strip(),
        capacity=capacity,
        participation_type=(data.get("participation_type") or "individual").strip(),
        team_min_size=int(data.get("team_min_size") or 1),
        team_max_size=int(data.get("team_max_size") or 1),
        fee=0.0,
        contact_info=(data.get("contact_info") or user.email).strip(),
        rules=(data.get("rules") or "").strip(),
        eligibility=(data.get("eligibility") or "Open to VVITU students").strip(),
        status=requested_status,
        is_featured=bool(data.get("is_featured", False)) if role_name in ADMIN_ROLES else False,
        created_by_id=user.id,
    )
    db.session.add(ev)
    db.session.flush()

    db.session.add(EventOrganizer(event_id=ev.id, user_id=user.id, designation="Primary Organizer"))

    faculty_id = data.get("faculty_coordinator_id")
    if faculty_id:
        fac = db.session.get(User, int(faculty_id))
        if fac:
            db.session.add(FacultyCoordinator(event_id=ev.id, user_id=fac.id, department_id=ev.organizing_department_id))

    if requested_status == "pending_approval":
        faculty_users = User.query.join(User.role).filter_by(name=ROLE_FACULTY_COORDINATOR).all()
        for f in faculty_users:
            notify_user(
                f.id,
                f"Approval Requested: {ev.title}",
                f"{user.full_name} submitted a new event proposal for review.",
                category="approval",
                link="/faculty/approvals",
            )

    record_audit(user.id, "EVENT_CREATE", "event", ev.id, f"Created event '{ev.title}' ({ev.status})")
    db.session.commit()
    return jsonify(ev.to_dict(include_details=True)), 201


@events_bp.patch("/<int:event_id>")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def update_event(event_id: int):
    user = current_db_user()
    ev = db.session.get(Event, event_id)
    if not ev:
        return jsonify({"error": "Event not found."}), 404
    if not _can_manage_event(user, ev):
        return jsonify({"error": "You can only modify events assigned to you."}), 403

    data = request.get_json(silent=True) or {}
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
            setattr(ev, field, (data.get(field) or "").strip())

    if "category_id" in data and data["category_id"]:
        ev.category_id = int(data["category_id"])
    if "organizing_department_id" in data:
        ev.organizing_department_id = int(data["organizing_department_id"]) if data["organizing_department_id"] else None
    if "capacity" in data:
        ev.capacity = max(1, int(data["capacity"]))
    if "team_min_size" in data:
        ev.team_min_size = max(1, int(data["team_min_size"]))
    if "team_max_size" in data:
        ev.team_max_size = max(1, int(data["team_max_size"]))
    ev.fee = 0.0
    if "is_featured" in data and user.role.name in ADMIN_ROLES:
        ev.is_featured = bool(data["is_featured"])

    if any(k in data for k in ("event_date", "start_time", "end_time", "venue")):
        for reg in ev.registrations:
            if reg.status == "confirmed":
                notify_user(
                    reg.user_id,
                    f"Schedule Update: {ev.title}",
                    f"Updated schedule: {ev.event_date} ({ev.start_time}-{ev.end_time}) at {ev.venue}.",
                    category="schedule",
                    link=f"/events/{ev.id}",
                )

    record_audit(user.id, "EVENT_UPDATE", "event", ev.id, f"Updated event '{ev.title}'")
    db.session.commit()
    return jsonify(ev.to_dict(include_details=True))


@events_bp.post("/<int:event_id>/submit-approval")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def submit_for_approval(event_id: int):
    user = current_db_user()
    ev = db.session.get(Event, event_id)
    if not ev:
        return jsonify({"error": "Event not found."}), 404
    if not _can_manage_event(user, ev):
        return jsonify({"error": "Not authorized for this event."}), 403

    ev.status = "pending_approval"
    faculty_users = User.query.join(User.role).filter_by(name=ROLE_FACULTY_COORDINATOR).all()
    for f in faculty_users:
        notify_user(
            f.id,
            f"Approval Requested: {ev.title}",
            f"{user.full_name} requested approval to publish '{ev.title}'.",
            category="approval",
            link="/faculty/approvals",
        )
    record_audit(user.id, "EVENT_SUBMIT_APPROVAL", "event", ev.id, "Submitted for faculty approval")
    db.session.commit()
    return jsonify(ev.to_dict())


@events_bp.post("/<int:event_id>/status")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def change_event_status(event_id: int):
    user = current_db_user()
    ev = db.session.get(Event, event_id)
    if not ev:
        return jsonify({"error": "Event not found."}), 404
    if not _can_manage_event(user, ev):
        return jsonify({"error": "Not authorized for this event."}), 403

    data = request.get_json(silent=True) or {}
    new_status = (data.get("status") or "").strip()
    if new_status not in VALID_STATUSES:
        return jsonify({"error": "Invalid event status."}), 400

    role_name = user.role.name if user.role else ""
    if role_name == ROLE_STUDENT_ORGANIZER and new_status in ("published", "registration_open") and ev.status not in ("approved", "published", "registration_open", "registration_closed"):
        return jsonify({"error": "Event must be approved by a Faculty Coordinator or Admin before publishing."}), 403

    ev.status = new_status
    if new_status == "cancelled":
        for reg in ev.registrations:
            if reg.status == "confirmed":
                notify_user(
                    reg.user_id,
                    f"Event Cancelled: {ev.title}",
                    f"We regret to inform you that '{ev.title}' scheduled for {ev.event_date} has been cancelled.",
                    category="cancellation",
                    link=f"/events/{ev.id}",
                )

    record_audit(user.id, "EVENT_STATUS_CHANGE", "event", ev.id, f"Status changed to {new_status}")
    db.session.commit()
    return jsonify(ev.to_dict())
