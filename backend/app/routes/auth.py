import hashlib
import os
import secrets
import urllib.parse
from datetime import timedelta

from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import create_access_token, jwt_required
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import get_db
from ..models import (
    COL_BRANCHES,
    COL_DEPARTMENTS,
    COL_ROLES,
    COL_USERS,
    next_seq,
    serialize_user,
    to_utc,
    utcnow,
)
from ..utils import (
    ROLE_STUDENT,
    ROLE_STUDENT_ORGANIZER,
    check_rate_limit,
    current_db_user,
    notify_user,
    record_audit,
    send_email,
    verify_google_id_token,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")
MAX_RESET_ATTEMPTS = 5


# Compute SHA-256 hex digest for reset tokens and OTP verification codes.
def _hash_secret(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


# Resolve the public frontend origin used to build clickable password reset email links.
def _reset_link_base() -> str:
    configured = (current_app.config.get("FRONTEND_URL") or os.getenv("FRONTEND_URL", "")).strip().rstrip("/")
    if configured:
        return configured
    try:
        origin = (request.headers.get("Origin") or "").strip().rstrip("/")
        if origin:
            return origin
        return (request.url_root or "").rstrip("/")
    except RuntimeError:
        return ""


# Look up and validate a password reset user by URL token or (email + 6-digit OTP code).
def _validate_reset_request(db, email: str, code_or_token: str) -> tuple[dict | None, tuple | None]:
    candidate = (code_or_token or "").strip()
    if not candidate:
        return None, (jsonify({"error": "Verification code or reset token is required."}), 400)

    digest = _hash_secret(candidate)
    clean_email = (email or "").strip().lower()
    user = db[COL_USERS].find_one({"reset_token_hash": digest})
    if not user and clean_email:
        by_email = db[COL_USERS].find_one({"email": clean_email})
        if by_email:
            attempts = int(by_email.get("reset_attempts") or 0)
            if attempts >= MAX_RESET_ATTEMPTS:
                return None, (jsonify({"error": "Too many invalid verification attempts. Please request a new code."}), 429)
            expires = to_utc(by_email.get("reset_token_expires"))
            if not expires or expires < utcnow():
                return None, (jsonify({"error": "Reset code has expired. Please request a new one."}), 400)
            if by_email.get("reset_code_hash") == digest or by_email.get("reset_token_hash") == digest:
                user = by_email
            else:
                new_attempts = attempts + 1
                update_fields: dict = {"reset_attempts": new_attempts}
                if new_attempts >= MAX_RESET_ATTEMPTS:
                    update_fields["reset_token_hash"] = None
                    update_fields["reset_code_hash"] = None
                    update_fields["reset_token_expires"] = None
                db[COL_USERS].update_one({"id": by_email["id"]}, {"$set": update_fields})
                remaining = MAX_RESET_ATTEMPTS - new_attempts
                msg = (
                    f"Invalid verification code. {remaining} attempt(s) remaining."
                    if remaining > 0
                    else "Too many invalid attempts. Please request a new verification code."
                )
                return None, (jsonify({"error": msg}), 400)

    if not user or not user.get("reset_token_expires"):
        return None, (jsonify({"error": "Invalid or expired reset code."}), 400)

    expires = to_utc(user["reset_token_expires"])
    if expires < utcnow():
        return None, (jsonify({"error": "Reset code has expired. Please request a new one."}), 400)

    return user, None


# Register a new Student or Student Organizer account with hashed password and validation.
@auth_bp.post("/register")
def register():
    limited = check_rate_limit(f"register:{request.remote_addr}", max_calls=15, window_seconds=60)
    if limited:
        return limited

    db = get_db()
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    requested_role = (data.get("role") or ROLE_STUDENT).strip()

    if len(full_name) < 2:
        return jsonify({"error": "Full name must be at least 2 characters."}), 400
    if "@" not in email or "." not in email.split("@")[-1]:
        return jsonify({"error": "Please enter a valid email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters."}), 400

    if requested_role not in (ROLE_STUDENT, ROLE_STUDENT_ORGANIZER):
        return jsonify({"error": "Self-registration is only permitted for Student or Student Organizer roles."}), 403

    if db[COL_USERS].find_one({"email": email}):
        return jsonify({"error": "An account with this email already exists."}), 409

    role_obj = db[COL_ROLES].find_one({"name": requested_role})
    if not role_obj:
        return jsonify({"error": "Requested role not configured."}), 400

    dept_id = data.get("department_id")
    branch_id = data.get("branch_id")
    if dept_id and not db[COL_DEPARTMENTS].find_one({"id": int(dept_id)}):
        return jsonify({"error": "Selected department does not exist."}), 400
    if branch_id and not db[COL_BRANCHES].find_one({"id": int(branch_id)}):
        return jsonify({"error": "Selected branch does not exist."}), 400

    user = {
        "id": next_seq(COL_USERS, db),
        "full_name": full_name,
        "email": email,
        "password_hash": generate_password_hash(password),
        "auth_provider": "local",
        "google_sub": "",
        "role_id": role_obj["id"],
        "department_id": int(dept_id) if dept_id else None,
        "branch_id": int(branch_id) if branch_id else None,
        "academic_year": (data.get("academic_year") or "").strip(),
        "section": (data.get("section") or "").strip(),
        "student_id": (data.get("student_id") or "").strip(),
        "phone": (data.get("phone") or "").strip(),
        "is_active": True,
        "reset_token_hash": None,
        "reset_token_expires": None,
        "created_at": utcnow(),
    }
    db[COL_USERS].insert_one(user)
    notify_user(
        user["id"],
        "Welcome to VVITU EventHub",
        "Your campus account is ready. Explore university-wide and branch-wise events now.",
        category="system",
        link="/events",
    )
    record_audit(user["id"], "USER_REGISTER", "user", user["id"], f"Registered as {requested_role}")

    token = create_access_token(identity=str(user["id"]), additional_claims={"role": role_obj["name"]})
    return jsonify({"access_token": token, "user": serialize_user(user, mdb=db)}), 201


# Return public Google OAuth Client ID status so frontend can initialize Google Sign-In.
@auth_bp.get("/google/config")
def google_config():
    client_id = (current_app.config.get("GOOGLE_CLIENT_ID") or os.getenv("GOOGLE_CLIENT_ID", "")).strip()
    return jsonify({"enabled": bool(client_id), "client_id": client_id})


# Verify a Google ID token, sign in or auto-create the Student account, and issue a JWT.
@auth_bp.post("/google")
def google_login():
    limited = check_rate_limit(f"google_login:{request.remote_addr}", max_calls=25, window_seconds=60)
    if limited:
        return limited

    client_id = (current_app.config.get("GOOGLE_CLIENT_ID") or os.getenv("GOOGLE_CLIENT_ID", "")).strip()
    if not client_id:
        return jsonify({"error": "Google Sign-In is not configured on the server yet. Add GOOGLE_CLIENT_ID to environment variables."}), 503

    data = request.get_json(silent=True) or {}
    credential = (data.get("credential") or "").strip()
    if not credential:
        return jsonify({"error": "Google credential token is required."}), 400

    verifier = current_app.config.get("GOOGLE_TOKEN_VERIFIER") or verify_google_id_token
    try:
        profile = verifier(credential, client_id)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 401

    db = get_db()
    email = profile["email"]
    user = db[COL_USERS].find_one({"email": email})
    status_code = 200

    if user:
        if not user.get("is_active", True):
            return jsonify({"error": "This account has been deactivated by an administrator."}), 403
        updates = {}
        if profile.get("sub") and not user.get("google_sub"):
            updates["google_sub"] = profile["sub"]
        if not user.get("auth_provider"):
            updates["auth_provider"] = "google"
        if updates:
            db[COL_USERS].update_one({"id": user["id"]}, {"$set": updates})
            user.update(updates)
        record_audit(user["id"], "GOOGLE_LOGIN", "user", user["id"], "Signed in via Google OAuth")
    else:
        student_role = db[COL_ROLES].find_one({"name": ROLE_STUDENT})
        if not student_role:
            return jsonify({"error": "Student role not configured."}), 500
        user = {
            "id": next_seq(COL_USERS, db),
            "full_name": profile["full_name"],
            "email": email,
            "password_hash": generate_password_hash(secrets.token_urlsafe(32)),
            "auth_provider": "google",
            "google_sub": profile.get("sub", ""),
            "role_id": student_role["id"],
            "department_id": None,
            "branch_id": None,
            "academic_year": "",
            "section": "",
            "student_id": "",
            "phone": "",
            "is_active": True,
            "reset_token_hash": None,
            "reset_token_expires": None,
            "created_at": utcnow(),
        }
        db[COL_USERS].insert_one(user)
        notify_user(
            user["id"],
            "Welcome to VVITU EventHub",
            "Signed in with Google. Update your Department, Branch, and Student ID in My Profile.",
            category="system",
            link="/profile",
        )
        record_audit(user["id"], "GOOGLE_REGISTER", "user", user["id"], "Registered via Google Sign-In")
        status_code = 201

    role_doc = db[COL_ROLES].find_one({"id": user.get("role_id")})
    role_name = role_doc["name"] if role_doc else ROLE_STUDENT
    token = create_access_token(identity=str(user["id"]), additional_claims={"role": role_name})
    return jsonify({"access_token": token, "user": serialize_user(user, mdb=db)}), status_code


# Authenticate a registered user with email and password and return a signed JWT token.
@auth_bp.post("/login")
def login():
    limited = check_rate_limit(f"login:{request.remote_addr}", max_calls=25, window_seconds=60)
    if limited:
        return limited

    db = get_db()
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    user = db[COL_USERS].find_one({"email": email})
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid email or password."}), 401
    if not user.get("is_active", True):
        return jsonify({"error": "This account has been deactivated by an administrator."}), 403

    role_doc = db[COL_ROLES].find_one({"id": user.get("role_id")})
    role_name = role_doc["name"] if role_doc else ROLE_STUDENT
    token = create_access_token(identity=str(user["id"]), additional_claims={"role": role_name})
    record_audit(user["id"], "USER_LOGIN", "user", user["id"], f"Logged in ({role_name})")
    return jsonify({"access_token": token, "user": serialize_user(user, mdb=db)})


# Generate a 15-minute 6-digit OTP + reset link, email via Google Apps Script webhook or SMTP when configured, and rate-limit requests.
@auth_bp.post("/forgot-password")
def forgot_password():
    limited = check_rate_limit(f"forgot:{request.remote_addr}", max_calls=10, window_seconds=60)
    if limited:
        return limited

    db = get_db()
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        return jsonify({"error": "Please enter a valid registered email address."}), 400

    user = db[COL_USERS].find_one({"email": email})
    email_sent = False
    response: dict = {
        "message": "If an account exists for that email, a 6-digit verification code and reset link have been sent.",
        "email_sent": False,
        "delivery_mode": "preview",
        "expires_in_minutes": 15,
    }
    if user:
        raw_code = f"{secrets.randbelow(900000) + 100000}"
        raw_token = secrets.token_urlsafe(24)
        expires = utcnow() + timedelta(minutes=15)
        db[COL_USERS].update_one(
            {"id": user["id"]},
            {
                "$set": {
                    "reset_code_hash": _hash_secret(raw_code),
                    "reset_token_hash": _hash_secret(raw_token),
                    "reset_token_expires": expires,
                    "reset_attempts": 0,
                }
            },
        )
        base = _reset_link_base()
        reset_link = f"{base}/forgot-password?{urllib.parse.urlencode({'email': email, 'token': raw_token})}"
        email_body = (
            f"Hello {user['full_name']},\n\n"
            f"Your VVITU EventHub 6-digit password reset code is: {raw_code}\n\n"
            f"Or click this link to reset your password directly (expires in 15 minutes):\n{reset_link}\n\n"
            "If you did not request a password reset, you can safely ignore this email."
        )
        html_body = f"""
        <div style="font-family:Arial,sans-serif;max-width:520px;margin:0 auto;padding:24px;border:1px solid #e2e8f0;border-radius:12px;">
          <h2 style="color:#172B45;margin:0 0 8px;">VVITU EventHub Password Reset</h2>
          <p style="color:#475569;font-size:14px;">Hello {user['full_name']}, use the verification code below within <strong>15 minutes</strong> to reset your password:</p>
          <div style="background:#F3F6FA;border-radius:10px;padding:16px;text-align:center;margin:18px 0;">
            <span style="font-size:28px;font-weight:800;letter-spacing:6px;color:#174A80;">{raw_code}</span>
          </div>
          <p style="text-align:center;margin:18px 0;">
            <a href="{reset_link}" style="display:inline-block;background:#E87555;color:#FFFFFF;text-decoration:none;font-weight:700;padding:12px 24px;border-radius:8px;">Reset Password Now</a>
          </p>
          <p style="color:#64748b;font-size:12px;">If you didn't request this, ignore this email.</p>
        </div>
        """
        email_sent = send_email(email, "VVITU EventHub Password Reset Code", email_body, html_body)
        notify_user(
            user["id"],
            "Password Reset Requested",
            "A 6-digit verification code valid for 15 minutes was issued for your account.",
            category="security",
            link="/forgot-password",
        )
        record_audit(user["id"], "PASSWORD_RESET_REQUEST", "user", user["id"], f"Generated OTP/reset token (email_sent={email_sent})")
        response["email_sent"] = email_sent
        if email_sent:
            response["delivery_mode"] = "email"
            response["message"] = f"We sent a 6-digit verification code and reset link to {email}."
        if not email_sent or current_app.config.get("TESTING"):
            response["dev_reset_code"] = raw_code
            response["dev_reset_token"] = raw_token

    return jsonify(response)


# Verify the 6-digit OTP code or email reset token before advancing to the new-password step.
@auth_bp.post("/verify-reset-code")
def verify_reset_code():
    limited = check_rate_limit(f"verify_reset:{request.remote_addr}", max_calls=20, window_seconds=60)
    if limited:
        return limited

    db = get_db()
    data = request.get_json(silent=True) or {}
    email = data.get("email") or ""
    code_or_token = data.get("code") or data.get("token") or ""
    _, err_resp = _validate_reset_request(db, email, code_or_token)
    if err_resp:
        return err_resp

    return jsonify({"valid": True, "message": "Verification code confirmed. Enter your new password."})


# Validate the OTP code or URL token, enforce password rules, and update the user's password hash.
@auth_bp.post("/reset-password")
def reset_password():
    db = get_db()
    data = request.get_json(silent=True) or {}
    email = data.get("email") or ""
    code_or_token = data.get("token") or data.get("code") or ""
    new_password = data.get("new_password") or ""

    if not code_or_token.strip() or len(new_password) < 6:
        return jsonify({"error": "Valid verification code/token and a password of at least 6 characters are required."}), 400

    user, err_resp = _validate_reset_request(db, email, code_or_token)
    if err_resp:
        return err_resp

    db[COL_USERS].update_one(
        {"id": user["id"]},
        {
            "$set": {
                "password_hash": generate_password_hash(new_password),
                "reset_token_hash": None,
                "reset_code_hash": None,
                "reset_token_expires": None,
                "reset_attempts": 0,
            }
        },
    )
    send_email(
        user["email"],
        "VVITU EventHub Password Changed",
        f"Hello {user['full_name']},\n\nYour VVITU EventHub password was updated successfully.",
    )
    notify_user(
        user["id"],
        "Password Changed Successfully",
        "Your VVITU EventHub account password has been updated.",
        category="security",
        link="/login",
    )
    record_audit(user["id"], "PASSWORD_RESET_COMPLETE", "user", user["id"], "Password updated via verified reset flow")
    return jsonify({"message": "Password reset successful. You can now sign in with your new password."})


# Return the authenticated user's full profile dictionary.
@auth_bp.get("/me")
@jwt_required()
def get_me():
    user = current_db_user()
    if not user:
        return jsonify({"error": "User not found."}), 404
    return jsonify(serialize_user(user))


# Update editable student/coordinator profile fields for the logged-in user.
@auth_bp.patch("/me")
@jwt_required()
def update_me():
    db = get_db()
    user = current_db_user()
    if not user:
        return jsonify({"error": "User not found."}), 404

    data = request.get_json(silent=True) or {}
    updates: dict = {}
    if "full_name" in data:
        name = (data.get("full_name") or "").strip()
        if len(name) < 2:
            return jsonify({"error": "Full name must be at least 2 characters."}), 400
        updates["full_name"] = name
    for field in ("phone", "academic_year", "section", "student_id"):
        if field in data:
            updates[field] = (data.get(field) or "").strip()
    if "department_id" in data:
        d_id = data.get("department_id")
        if d_id and not db[COL_DEPARTMENTS].find_one({"id": int(d_id)}):
            return jsonify({"error": "Invalid department."}), 400
        updates["department_id"] = int(d_id) if d_id else None
    if "branch_id" in data:
        b_id = data.get("branch_id")
        if b_id and not db[COL_BRANCHES].find_one({"id": int(b_id)}):
            return jsonify({"error": "Invalid branch."}), 400
        updates["branch_id"] = int(b_id) if b_id else None

    if updates:
        db[COL_USERS].update_one({"id": user["id"]}, {"$set": updates})
        user.update(updates)

    record_audit(user["id"], "PROFILE_UPDATE", "user", user["id"], "Updated profile details")
    return jsonify(serialize_user(user, mdb=db))


# Record logout audit activity for the authenticated user session.
@auth_bp.post("/logout")
@jwt_required()
def logout():
    user = current_db_user()
    if user:
        record_audit(user["id"], "USER_LOGOUT", "user", user["id"], "User logged out")
    return jsonify({"message": "Logged out successfully."})
