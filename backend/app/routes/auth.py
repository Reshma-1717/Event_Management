import hashlib
import secrets
from datetime import timedelta

from flask import Blueprint, jsonify, request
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
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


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


@auth_bp.post("/forgot-password")
def forgot_password():
    limited = check_rate_limit(f"forgot:{request.remote_addr}", max_calls=10, window_seconds=60)
    if limited:
        return limited

    db = get_db()
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    user = db[COL_USERS].find_one({"email": email})

    response = {
        "message": "If an account exists for that email, a password reset token has been generated."
    }
    if user:
        raw_token = secrets.token_urlsafe(24)
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        expires = utcnow() + timedelta(minutes=30)
        db[COL_USERS].update_one(
            {"id": user["id"]},
            {"$set": {"reset_token_hash": token_hash, "reset_token_expires": expires}},
        )
        notify_user(
            user["id"],
            "Password Reset Requested",
            "Use your reset token within 30 minutes to set a new password.",
            category="security",
            link="/forgot-password",
        )
        record_audit(user["id"], "PASSWORD_RESET_REQUEST", "user", user["id"], "Generated password reset token")
        response["dev_reset_token"] = raw_token

    return jsonify(response)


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
    record_audit(user["id"], "PASSWORD_RESET_COMPLETE", "user", user["id"], "Password updated via reset token")
    return jsonify({"message": "Password reset successful. You can now sign in."})


@auth_bp.get("/me")
@jwt_required()
def get_me():
    user = current_db_user()
    if not user:
        return jsonify({"error": "User not found."}), 404
    return jsonify(serialize_user(user))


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


@auth_bp.post("/logout")
@jwt_required()
def logout():
    user = current_db_user()
    if user:
        record_audit(user["id"], "USER_LOGOUT", "user", user["id"], "User logged out")
    return jsonify({"message": "Logged out successfully."})
