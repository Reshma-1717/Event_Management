import re
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from ..extensions import db
from ..models import Approval, Branch, Department, Event, EventCategory
from ..utils import (
    EVENT_PARTICIPATION_MODES,
    EVENT_SCOPES,
    EVENT_STATUSES,
    FACULTY_AND_ADMIN_ROLES,
    ORGANIZER_AND_UP_ROLES,
    PUBLIC_EVENT_STATUSES,
    current_db_user,
    roles_required,
)

events_bp = Blueprint("events", __name__, url_prefix="/api")

ALLOWED_EVENT_TRANSITIONS = {
    "draft": {"pending_approval", "cancelled"},
    "changes_requested": {"pending_approval", "draft", "cancelled"},
    "rejected": {"pending_approval", "draft", "cancelled"},
    "pending_approval": {"draft", "cancelled"},
    "approved": {"published", "registration_open", "cancelled"},
    "published": {"registration_open", "completed", "cancelled"},
    "registration_open": {"published", "completed", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}


def _optional_user():
    try:
        verify_jwt_in_request(optional=True)
    except Exception:
        return None
    if get_jwt_identity() is None:
        return None
    return current_db_user()


def _parse_iso_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _make_unique_slug(title: str, exclude_id: int | None = None) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "campus-event"
    candidate = base[:180]
    suffix = 2
    while True:
        existing = Event.query.filter_by(slug=candidate).first()
        if not existing or (exclude_id is not None and existing.id == exclude_id):
            return candidate
        candidate = f"{base[:170]}-{suffix}"
        suffix += 1


def _validate_event_dates(start_at: datetime, end_at: datetime, reg_deadline: datetime) -> str | None:
    if end_at <= start_at:
        return "Event end time must be after the start time."
    if reg_deadline > end_at:
        return "Registration deadline cannot be after the event ends."
    return None


@events_bp.get("/categories")
def list_categories():
    cats = EventCategory.query.filter_by(is_active=True).order_by(EventCategory.id.asc()).all()
    return jsonify([c.to_dict() for c in cats])


@events_bp.get("/events")
def list_events():
    user = _optional_user()
    role_name = user.role.name if user and user.role else None
    is_privileged = role_name in FACULTY_AND_ADMIN_ROLES

    query = Event.query
    mine = request.args.get("mine", "false").lower() == "true"
    status_filter = (request.args.get("status") or "").strip()

    if mine:
        if not user:
            return jsonify({"error": "Authentication is required to view your events."}), 401
        query = query.filter(Event.created_by_id == user.id)
        if status_filter:
            query = query.filter(Event.status == status_filter)
    elif status_filter:
        if status_filter not in EVENT_STATUSES:
            return jsonify({"error": "Invalid status filter."}), 400
        if status_filter not in PUBLIC_EVENT_STATUSES and not is_privileged:
            if user and role_name == "student_organizer":
                query = query.filter(Event.status == status_filter, Event.created_by_id == user.id)
            else:
                return jsonify({"error": "You do not have permission to view non-public events."}), 403
        else:
            query = query.filter(Event.status == status_filter)
    else:
        if not is_privileged:
            query = query.filter(Event.status.in_(PUBLIC_EVENT_STATUSES))

    q = (request.args.get("q") or "").strip()
    if q:
        like_term = f"%{q}%"
        query = query.filter(
            (Event.title.ilike(like_term))
            | (Event.summary.ilike(like_term))
            | (Event.venue.ilike(like_term))
            | (Event.sac_council.ilike(like_term))
        )

    category_id = request.args.get("category_id")
    if category_id:
        query = query.filter(Event.category_id == int(category_id))

    department_id = request.args.get("department_id")
    if department_id:
        dept = db.session.get(Department, int(department_id))
        if dept:
            query = query.filter(
                (Event.department_id == dept.id)
                | (Event.scope.in_(["college_wide", "inter_college"]))
                | (Event.allowed_department_codes.ilike(f"%{dept.code}%"))
            )
        else:
            query = query.filter(Event.department_id == int(department_id))

    scope = (request.args.get("scope") or "").strip()
    if scope:
        if scope not in EVENT_SCOPES:
            return jsonify({"error": "Invalid scope filter."}), 400
        query = query.filter(Event.scope == scope)

    participation_mode = (request.args.get("participation_mode") or "").strip()
    if participation_mode:
        if participation_mode not in EVENT_PARTICIPATION_MODES:
            return jsonify({"error": "Invalid participation mode."}), 400
        query = query.filter(Event.participation_mode == participation_mode)

    if request.args.get("upcoming", "false").lower() == "true":
        query = query.filter(Event.end_at >= datetime.now(timezone.utc))

    events = query.order_by(Event.start_at.asc()).all()
    return jsonify([e.to_dict() for e in events])


@events_bp.get("/events/<int:event_id>")
def get_event(event_id: int):
    event = db.session.get(Event, event_id)
    if not event:
        return jsonify({"error": "Event not found."}), 404

    user = _optional_user()
    role_name = user.role.name if user and user.role else None
    can_manage = bool(user and (event.created_by_id == user.id or role_name in FACULTY_AND_ADMIN_ROLES))

    if event.status not in PUBLIC_EVENT_STATUSES and not can_manage:
        return jsonify({"error": "Event not found or awaiting publication."}), 404

    return jsonify(event.to_dict(include_approvals=can_manage))


@events_bp.post("/events")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def create_event():
    user = current_db_user()
    data = request.get_json(silent=True) or {}

    title = (data.get("title") or "").strip()
    if len(title) < 3:
        return jsonify({"error": "Event title must be at least 3 characters."}), 400

    category_id = data.get("category_id")
    if not category_id or not db.session.get(EventCategory, int(category_id)):
        return jsonify({"error": "Please select a valid event category."}), 400

    scope = (data.get("scope") or "college_wide").strip()
    if scope not in EVENT_SCOPES:
        return jsonify({"error": "Invalid participation scope."}), 400

    participation_mode = (data.get("participation_mode") or "solo").strip()
    if participation_mode not in EVENT_PARTICIPATION_MODES:
        return jsonify({"error": "Invalid participation mode."}), 400

    dept_id = data.get("department_id")
    if dept_id and not db.session.get(Department, int(dept_id)):
        return jsonify({"error": "Selected department does not exist."}), 400

    branch_id = data.get("branch_id")
    if branch_id and not db.session.get(Branch, int(branch_id)):
        return jsonify({"error": "Selected branch does not exist."}), 400

    try:
        start_at = _parse_iso_datetime(data.get("start_at"))
        end_at = _parse_iso_datetime(data.get("end_at"))
        reg_deadline = _parse_iso_datetime(data.get("registration_deadline")) or start_at
    except ValueError:
        return jsonify({"error": "Invalid ISO date/time format provided."}), 400

    if not start_at or not end_at or not reg_deadline:
        return jsonify({"error": "Start time and end time are required."}), 400

    date_err = _validate_event_dates(start_at, end_at, reg_deadline)
    if date_err:
        return jsonify({"error": date_err}), 400

    min_team = int(data.get("min_team_size") or 1)
    max_team = int(data.get("max_team_size") or (1 if participation_mode == "solo" else 4))
    if participation_mode == "solo":
        min_team, max_team = 1, 1
    elif min_team < 1 or max_team < min_team:
        return jsonify({"error": "Team size bounds are invalid (min >= 1 and max >= min)."}), 400

    max_participants = int(data.get("max_participants") or 150)
    if max_participants < 1:
        return jsonify({"error": "Max participants must be at least 1."}), 400

    allowed_codes = data.get("allowed_department_codes") or []
    if isinstance(allowed_codes, list):
        allowed_codes_str = ",".join(str(c).strip().upper() for c in allowed_codes if str(c).strip())
    else:
        allowed_codes_str = ",".join(c.strip().upper() for c in str(allowed_codes).split(",") if c.strip())

    submit_now = bool(data.get("submit"))
    initial_status = "pending_approval" if submit_now else "draft"

    event = Event(
        title=title,
        slug=_make_unique_slug(title),
        summary=(data.get("summary") or "").strip(),
        description=(data.get("description") or "").strip(),
        category_id=int(category_id),
        department_id=int(dept_id) if dept_id else None,
        branch_id=int(branch_id) if branch_id else None,
        scope=scope,
        allowed_department_codes=allowed_codes_str,
        sac_council=(data.get("sac_council") or "").strip(),
        participation_mode=participation_mode,
        min_team_size=min_team,
        max_team_size=max_team,
        max_participants=max_participants,
        venue=(data.get("venue") or "VVITU Main Auditorium").strip(),
        start_at=start_at,
        end_at=end_at,
        registration_deadline=reg_deadline,
        status=initial_status,
        created_by_id=user.id,
    )
    db.session.add(event)
    db.session.flush()

    if submit_now:
        db.session.add(
            Approval(
                event_id=event.id,
                reviewer_id=user.id,
                action="submitted",
                remarks=(data.get("remarks") or "Submitted for faculty coordinator review.").strip(),
            )
        )

    db.session.commit()
    return jsonify(event.to_dict(include_approvals=True)), 201


@events_bp.patch("/events/<int:event_id>")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def update_event(event_id: int):
    event = db.session.get(Event, event_id)
    if not event:
        return jsonify({"error": "Event not found."}), 404

    user = current_db_user()
    role_name = user.role.name if user and user.role else ""
    if event.created_by_id != user.id and role_name not in FACULTY_AND_ADMIN_ROLES:
        return jsonify({"error": "You can only modify your own events."}), 403

    data = request.get_json(silent=True) or {}
    editable_fields = {
        "title",
        "summary",
        "description",
        "category_id",
        "department_id",
        "branch_id",
        "scope",
        "allowed_department_codes",
        "sac_council",
        "participation_mode",
        "min_team_size",
        "max_team_size",
        "max_participants",
        "venue",
        "start_at",
        "end_at",
        "registration_deadline",
    }

    if any(k in data for k in editable_fields):
        if event.status not in {"draft", "changes_requested", "rejected", "approved"} and role_name not in FACULTY_AND_ADMIN_ROLES:
            return jsonify({"error": f"Cannot edit details while event is '{event.status}'."}), 400

        if "title" in data:
            title = (data.get("title") or "").strip()
            if len(title) < 3:
                return jsonify({"error": "Event title must be at least 3 characters."}), 400
            event.title = title
            event.slug = _make_unique_slug(title, exclude_id=event.id)
        if "summary" in data:
            event.summary = (data.get("summary") or "").strip()
        if "description" in data:
            event.description = (data.get("description") or "").strip()
        if "venue" in data:
            event.venue = (data.get("venue") or "").strip() or event.venue
        if "sac_council" in data:
            event.sac_council = (data.get("sac_council") or "").strip()
        if "category_id" in data:
            cat_id = int(data["category_id"])
            if not db.session.get(EventCategory, cat_id):
                return jsonify({"error": "Invalid event category."}), 400
            event.category_id = cat_id
        if "department_id" in data:
            d_id = data.get("department_id")
            if d_id and not db.session.get(Department, int(d_id)):
                return jsonify({"error": "Invalid department."}), 400
            event.department_id = int(d_id) if d_id else None
        if "branch_id" in data:
            b_id = data.get("branch_id")
            if b_id and not db.session.get(Branch, int(b_id)):
                return jsonify({"error": "Invalid branch."}), 400
            event.branch_id = int(b_id) if b_id else None
        if "scope" in data:
            scope = (data.get("scope") or "").strip()
            if scope not in EVENT_SCOPES:
                return jsonify({"error": "Invalid scope."}), 400
            event.scope = scope
        if "allowed_department_codes" in data:
            codes = data.get("allowed_department_codes") or []
            if isinstance(codes, list):
                event.allowed_department_codes = ",".join(str(c).strip().upper() for c in codes if str(c).strip())
            else:
                event.allowed_department_codes = ",".join(c.strip().upper() for c in str(codes).split(",") if c.strip())
        if "participation_mode" in data:
            mode = (data.get("participation_mode") or "").strip()
            if mode not in EVENT_PARTICIPATION_MODES:
                return jsonify({"error": "Invalid participation mode."}), 400
            event.participation_mode = mode
        if "min_team_size" in data:
            event.min_team_size = int(data["min_team_size"])
        if "max_team_size" in data:
            event.max_team_size = int(data["max_team_size"])
        if event.participation_mode == "solo":
            event.min_team_size, event.max_team_size = 1, 1
        elif event.min_team_size < 1 or event.max_team_size < event.min_team_size:
            return jsonify({"error": "Team size bounds are invalid."}), 400
        if "max_participants" in data:
            cap = int(data["max_participants"])
            if cap < 1:
                return jsonify({"error": "Max participants must be at least 1."}), 400
            event.max_participants = cap

        try:
            if "start_at" in data:
                event.start_at = _parse_iso_datetime(data["start_at"]) or event.start_at
            if "end_at" in data:
                event.end_at = _parse_iso_datetime(data["end_at"]) or event.end_at
            if "registration_deadline" in data:
                event.registration_deadline = _parse_iso_datetime(data["registration_deadline"]) or event.registration_deadline
        except ValueError:
            return jsonify({"error": "Invalid ISO date/time format."}), 400

        date_err = _validate_event_dates(event.start_at, event.end_at, event.registration_deadline)
        if date_err:
            return jsonify({"error": date_err}), 400

    new_status = (data.get("status") or "").strip()
    if new_status and new_status != event.status:
        if new_status not in EVENT_STATUSES:
            return jsonify({"error": "Invalid target status."}), 400
        allowed_next = ALLOWED_EVENT_TRANSITIONS.get(event.status, set())
        if new_status not in allowed_next:
            return jsonify({"error": f"Cannot transition event from '{event.status}' to '{new_status}'."}), 400

        event.status = new_status
        action_name = {
            "pending_approval": "submitted",
            "published": "published",
            "registration_open": "published",
            "cancelled": "cancelled",
            "completed": "completed",
            "draft": "reverted_to_draft",
        }.get(new_status, new_status)

        db.session.add(
            Approval(
                event_id=event.id,
                reviewer_id=user.id,
                action=action_name,
                remarks=(data.get("remarks") or f"Status updated to {new_status}.").strip(),
            )
        )

    db.session.commit()
    return jsonify(event.to_dict(include_approvals=True))
