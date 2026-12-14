import time
from collections import defaultdict, deque
from functools import wraps
from typing import Any, Callable, Optional

from flask import current_app, jsonify
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from .extensions import db
from .models import User

ROLE_SUPER_ADMIN = "super_admin"
ROLE_COLLEGE_ADMIN = "college_admin"
ROLE_FACULTY_COORDINATOR = "faculty_coordinator"
ROLE_DEPT_COORDINATOR = "dept_coordinator"
ROLE_STUDENT_ORGANIZER = "student_organizer"
ROLE_STUDENT = "student"

ADMIN_ROLES = {ROLE_SUPER_ADMIN, ROLE_COLLEGE_ADMIN}
FACULTY_AND_ADMIN_ROLES = {ROLE_SUPER_ADMIN, ROLE_COLLEGE_ADMIN, ROLE_FACULTY_COORDINATOR, ROLE_DEPT_COORDINATOR}
ORGANIZER_AND_UP_ROLES = FACULTY_AND_ADMIN_ROLES | {ROLE_STUDENT_ORGANIZER}

EVENT_SCOPES = {
    "college_wide",
    "department_specific",
    "branch_specific",
    "multi_department",
    "inter_college",
}

EVENT_PARTICIPATION_MODES = {"solo", "team", "both"}

EVENT_STATUSES = {
    "draft",
    "pending_approval",
    "changes_requested",
    "approved",
    "rejected",
    "published",
    "registration_open",
    "completed",
    "cancelled",
}

PUBLIC_EVENT_STATUSES = {"published", "registration_open", "completed"}

_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


def current_db_user() -> Optional[User]:
    identity = get_jwt_identity()
    if identity is None:
        return None
    return db.session.get(User, int(identity))


def roles_required(*allowed_roles: str) -> Callable:
    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        def wrapper(*args: Any, **kwargs: Any):
            verify_jwt_in_request()
            user = current_db_user()
            if not user or not user.is_active:
                return jsonify({"error": "Account is inactive or unavailable."}), 401
            role_name = user.role.name if user.role else ""
            if allowed_roles and role_name not in allowed_roles:
                return jsonify({"error": "You do not have permission for this action."}), 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def check_rate_limit(bucket_key: str, max_calls: int = 20, window_seconds: int = 60) -> Optional[tuple[Any, int]]:
    if current_app.config.get("TESTING"):
        return None
    now = time.time()
    q = _rate_buckets[bucket_key]
    while q and q[0] < now - window_seconds:
        q.popleft()
    if len(q) >= max_calls:
        return jsonify({"error": "Too many requests. Please wait a moment and try again."}), 429
    q.append(now)
    return None
