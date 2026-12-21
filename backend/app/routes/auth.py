import hashlib
import os
import secrets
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


# Generate a 30-minute SHA-256 password reset token, send reset email if SMTP is configured, and notify user.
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
        "message": "If an account exists for that email, a password reset token has been generated.",
        "email_sent": False,
    }
    if user:
        raw_token = secrets.token_urlsafe(24)
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        expires = utcnow() + timedelta(minutes=30)
        db[COL_USERS].update_one(
            {"id": user["id"]},
            {"$set": {"reset_token_hash": token_hash, "reset_token_expires": expires}},
        )
        email_body = (
            f"Hello {user['full_name']},\n\n"
            f"Use this VVITU EventHub password reset token within 30 minutes:\n{raw_token}\n\n"
            "If you did not request a password reset, you can ignore this email."
        )
        email_sent = send_email(email, "VVITU EventHub Password Reset Token", email_body)
        notify_user(
            user["id"],
            "Password Reset Requested",
            "Use your reset token within 30 minutes to set a new password.",
            category="security",
            link="/forgot-password",
        )
        record_audit(user["id"], "PASSWORD_RESET_REQUEST", "user", user["id"], f"Generated reset token (email_sent={email_sent})")
        response["email_sent"] = email_sent
        if email_sent:
            response["message"] = f"Password reset token sent to {email}. Enter it below to set your new password."
        if not email_sent or current_app.config.get("TESTING"):
            response["dev_reset_token"] = raw_token

    return jsonify(response)


# Validate the password reset token, check expiration, and update the user's password hash.
@auth_bp.post("/reset-password")
def reset_password():
    db = get_db()
    data = request.get_json(silent=True) or {}
    token = (data.get("token") or "").strip()
    new_password = data.get("new_password") or ""

    if not token or len(new_password) < 6:
        return jsonify({"error": "Valid reset token and a password of at least 6 characters are required."}), 400

    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    user = db[COL_USERS].find_one({"reset_token_hash": token_hash})
    if not user or not user.get("reset_token_expires"):
        return jsonify({"error": "Invalid or expired reset token."}), 400

    expires = to_utc(user["reset_token_expires"])
    if expires < utcnow():
        return jsonify({"error": "Reset token has expired. Please request a new one."}), 400

    db[COL_USERS].update_one(
        {"id": user["id"]},
        {
            "$set": {
                "password_hash": generate_password_hash(new_password),
                "reset_token_hash": None,
                "reset_token_expires": None,
            }
        },
    )
    notify_user(
        user["id"],
        "Password Changed Successfully",
        "Your VVITU EventHub account password has been updated.",
        category="security",
        link="/login",
    )
    record_audit(user["id"], "PASSWORD_RESET_COMPLETE", "user", user["id"], "Password updated via reset token")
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
