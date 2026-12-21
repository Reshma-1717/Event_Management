import base64
import io
import json
import os
import re
import secrets
import smtplib
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict, deque
from email.message import EmailMessage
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


# Convert any title or label into a URL-safe lowercase slug.
def slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return cleaned or f"item-{secrets.token_hex(3)}"


# Look up and return the role name string for a user document.
def user_role_name(user: Optional[dict]) -> str:
    if not user:
        return ""
    if user.get("role_name"):
        return user["role_name"]
    role = get_db()[COL_ROLES].find_one({"id": user.get("role_id")})
    return role["name"] if role else ""


# Fetch the currently authenticated user document using the JWT identity.
def current_db_user() -> Optional[dict]:
    identity = get_jwt_identity()
    if identity is None:
        return None
    doc = get_db()[COL_USERS].find_one({"id": int(identity)})
    if doc:
        doc["role_name"] = user_role_name(doc)
    return doc


# Route decorator that verifies JWT authentication and checks allowed user roles.
def roles_required(*allowed_roles: str) -> Callable:
    def decorator(fn: Callable) -> Callable:
        # Inner Flask view wrapper enforcing active user account and role permission.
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


# Apply sliding-window request rate limiting per client key (disabled during pytest).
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


# Record an administrative or user security action inside the audit_logs collection.
def record_audit(
    actor_id: Optional[int],
    action: str,
    entity_type: str,
    entity_id: Any = "",
    details: str = "",
) -> None:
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


# Insert an in-app notification alert for the specified user ID.
def notify_user(
    user_id: int,
    title: str,
    message: str,
    category: str = "general",
    link: str = "",
) -> None:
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


# Return configured Google Apps Script or HTTPS email webhook URL from Flask config or environment variables.
def _configured_email_webhook_url() -> str:
    try:
        cfg_val = (current_app.config.get("GOOGLE_SCRIPT_WEBHOOK_URL") or "").strip()
        if cfg_val:
            return cfg_val
    except RuntimeError:
        pass
    for key in ("GOOGLE_SCRIPT_WEBHOOK_URL", "GOOGLE_APPS_SCRIPT_URL", "EMAIL_WEBHOOK_URL"):
        val = (os.getenv(key) or "").strip()
        if val:
            return val
    return ""


# Deliver an email payload over HTTPS to a Google Apps Script Web App webhook without requiring an API key.
def _send_via_google_script_webhook(
    webhook_url: str,
    to_email: str,
    subject: str,
    body: str,
    html_body: Optional[str] = None,
) -> bool:
    if not webhook_url.lower().startswith(("https://", "http://")):
        return False

    payload = {
        "to": to_email,
        "subject": subject,
        "body": body,
        "html": html_body or "",
        "sender_name": "VVITU EventHub",
    }

    custom_sender = None
    try:
        custom_sender = current_app.config.get("EMAIL_WEBHOOK_SENDER")
    except RuntimeError:
        custom_sender = None
    if callable(custom_sender):
        return bool(custom_sender(webhook_url, payload))

    try:
        req = urllib.request.Request(
            webhook_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            if not (200 <= resp.status < 300):
                return False
            raw_text = resp.read().decode("utf-8", errors="ignore").strip()
            lowered = raw_text.lower()
            if lowered.startswith(("<!doctype", "<html")) or "accounts.google.com" in lowered:
                return False
            if raw_text.startswith("{"):
                parsed = json.loads(raw_text)
                if parsed.get("ok") is False or parsed.get("status") == "error" or parsed.get("error"):
                    return False
            return True
    except Exception as exc:
        try:
            current_app.logger.warning("Google Apps Script webhook email failed: %s", exc)
        except RuntimeError:
            pass
        return False


# Check whether a Google Apps Script HTTPS webhook, SMTP server, or Resend provider is configured.
def is_email_configured() -> bool:
    if _configured_email_webhook_url():
        return True
    if os.getenv("RESEND_API_KEY", "").strip():
        return True
    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASSWORD", "").strip()
    return bool(user and password)


# Send a transactional email via Google Apps Script HTTPS webhook (no API key), falling back to SMTP or Resend.
def send_email(to_email: str, subject: str, body: str, html_body: Optional[str] = None) -> bool:
    webhook_url = _configured_email_webhook_url()
    if webhook_url and _send_via_google_script_webhook(webhook_url, to_email, subject, body, html_body):
        return True

    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASSWORD", "").strip()
    host = os.getenv("SMTP_HOST", "").strip() or ("smtp.gmail.com" if user else "")
    if host and user and password:
        try:
            port = int(os.getenv("SMTP_PORT", "587"))
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = os.getenv("EMAIL_FROM", "").strip() or user
            msg["To"] = to_email
            msg.set_content(body)
            if html_body:
                msg.add_alternative(html_body, subtype="html")
            if port == 465:
                with smtplib.SMTP_SSL(host, port, timeout=8) as server:
                    server.login(user, password)
                    server.send_message(msg)
            else:
                with smtplib.SMTP(host, port, timeout=8) as server:
                    server.starttls()
                    server.login(user, password)
                    server.send_message(msg)
            return True
        except Exception:
            pass

    resend_key = os.getenv("RESEND_API_KEY", "").strip()
    if resend_key:
        try:
            sender = os.getenv("EMAIL_FROM", "").strip() or "VVITU EventHub <onboarding@resend.dev>"
            payload = {"from": sender, "to": [to_email], "subject": subject, "text": body}
            if html_body:
                payload["html"] = html_body
            req = urllib.request.Request(
                "https://api.resend.com/emails",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Authorization": f"Bearer {resend_key}", "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                if 200 <= resp.status < 300:
                    return True
        except Exception:
            pass

    return False


# Verify a Google Identity Services ID token against Google's tokeninfo API and expected Client ID.
def verify_google_id_token(id_token: str, expected_client_id: str) -> dict[str, Any]:
    if not id_token or not expected_client_id:
        raise ValueError("Missing Google credential or client configuration.")
    url = "https://oauth2.googleapis.com/tokeninfo?" + urllib.parse.urlencode({"id_token": id_token})
    try:
        with urllib.request.urlopen(url, timeout=8) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise ValueError("Google rejected the sign-in token.") from exc
    except Exception as exc:
        raise ValueError("Unable to verify Google token with Google servers.") from exc

    if payload.get("aud") != expected_client_id:
        raise ValueError("Google token audience mismatch.")
    email = (payload.get("email") or "").strip().lower()
    verified = payload.get("email_verified") in (True, "true", "True")
    if not email or not verified:
        raise ValueError("Google account email is not verified.")

    return {
        "email": email,
        "full_name": (payload.get("name") or email.split("@")[0]).strip(),
        "sub": str(payload.get("sub") or ""),
    }


# Render a base64-encoded PNG QR code data URL for a registration payload.
def generate_qr_base64(payload_text: str) -> str:
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(payload_text)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#172B45", back_color="#FFFFFF")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


# Validate an uploaded image extension, size, and binary integrity before saving to uploads/.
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
