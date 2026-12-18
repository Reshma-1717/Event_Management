import base64
import io
import os
import re
import secrets
import time
from collections import defaultdict, deque
from functools import wraps
from pathlib import Path
from typing import Any, Callable, Optional

import qrcode
from flask import current_app, jsonify, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from PIL import Image

from .extensions import get_db
from .models import COL_AUDIT_LOGS, COL_NOTIFICATIONS, COL_ROLES, COL_USERS, next_seq, utcnow

ROLE_SUPER_ADMIN = "super_admin"
ROLE_COLLEGE_ADMIN = "college_admin"
ROLE_FACULTY_COORDINATOR = "faculty_coordinator"
ROLE_DEPT_COORDINATOR = "dept_coordinator"
ROLE_STUDENT_ORGANIZER = "student_organizer"
ROLE_STUDENT = "student"

ADMIN_ROLES = {ROLE_SUPER_ADMIN, ROLE_COLLEGE_ADMIN}
FACULTY_AND_ADMIN_ROLES = {ROLE_SUPER_ADMIN, ROLE_COLLEGE_ADMIN, ROLE_FACULTY_COORDINATOR, ROLE_DEPT_COORDINATOR}
ORGANIZER_AND_UP_ROLES = FACULTY_AND_ADMIN_ROLES | {ROLE_STUDENT_ORGANIZER}

ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


def slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return cleaned or f"item-{secrets.token_hex(3)}"


def user_role_name(user: Optional[dict]) -> str:
    """Resolve the string role name for a user document."""
    if not user:
        return ""
    if user.get("role_name"):
        return user["role_name"]
    role = get_db()[COL_ROLES].find_one({"id": user.get("role_id")})
    return role["name"] if role else ""


def current_db_user() -> Optional[dict]:
    """Load the authenticated user document from MongoDB."""
    identity = get_jwt_identity()
    if identity is None:
        return None
    doc = get_db()[COL_USERS].find_one({"id": int(identity)})
    if doc:
        doc["role_name"] = user_role_name(doc)
    return doc


def roles_required(*allowed_roles: str) -> Callable:
    """Decorator enforcing JWT authentication and MongoDB role membership."""
    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        def wrapper(*args: Any, **kwargs: Any):
            verify_jwt_in_request()
            user = current_db_user()
            if not user or not user.get("is_active", True):
                return jsonify({"error": "Account is inactive or unavailable."}), 401
            role_name = user.get("role_name", "")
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


def record_audit(
    actor_id: Optional[int],
    action: str,
    entity_type: str,
    entity_id: Any = "",
    details: str = "",
) -> None:
    """Insert an audit log document into MongoDB."""
    ip = ""
    try:
        ip = request.remote_addr or ""
    except RuntimeError:
        pass
    db = get_db()
    db[COL_AUDIT_LOGS].insert_one(
        {
            "id": next_seq(COL_AUDIT_LOGS, db),
            "actor_id": actor_id,
            "action": action,
            "entity_type": entity_type,
            "entity_id": str(entity_id),
            "details": details,
            "ip_address": ip,
            "created_at": utcnow(),
        }
    )


def notify_user(
    user_id: int,
    title: str,
    message: str,
    category: str = "general",
    link: str = "",
) -> None:
    """Insert an in-app notification document into MongoDB."""
    db = get_db()
    db[COL_NOTIFICATIONS].insert_one(
        {
            "id": next_seq(COL_NOTIFICATIONS, db),
            "user_id": user_id,
            "title": title,
            "message": message,
            "category": category,
            "link": link,
            "is_read": False,
            "created_at": utcnow(),
        }
    )


def generate_qr_base64(payload_text: str) -> str:
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(payload_text)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#172B45", back_color="#FFFFFF")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def save_validated_image(file_storage: Any, upload_dir: str) -> str:
    filename = getattr(file_storage, "filename", "") or ""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError("Only PNG, JPG, JPEG, and WEBP images are allowed.")

    raw_bytes = file_storage.read()
    if not raw_bytes:
        raise ValueError("Uploaded image is empty.")
    if len(raw_bytes) > 5 * 1024 * 1024:
        raise ValueError("Image exceeds 5 MB size limit.")

    try:
        img = Image.open(io.BytesIO(raw_bytes))
        img.verify()
    except Exception as exc:
        raise ValueError("Uploaded file is not a valid image.") from exc

    os.makedirs(upload_dir, exist_ok=True)
    safe_name = f"vvitu_{secrets.token_hex(8)}.{ext}"
    target = Path(upload_dir) / safe_name
    target.write_bytes(raw_bytes)
    return f"/uploads/{safe_name}"
