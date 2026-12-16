import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, jwt_required
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from ..models import Branch, Department, Role, User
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

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "An account with this email already exists."}), 409

    role_obj = Role.query.filter_by(name=requested_role).first()
    if not role_obj:
        return jsonify({"error": "Requested role not configured."}), 400

    dept_id = data.get("department_id")
    branch_id = data.get("branch_id")
    if dept_id and not db.session.get(Department, int(dept_id)):
        return jsonify({"error": "Selected department does not exist."}), 400
    if branch_id and not db.session.get(Branch, int(branch_id)):
        return jsonify({"error": "Selected branch does not exist."}), 400

    user = User(
        full_name=full_name,
        email=email,
        password_hash=generate_password_hash(password),
        role_id=role_obj.id,
        department_id=int(dept_id) if dept_id else None,
        branch_id=int(branch_id) if branch_id else None,
        academic_year=(data.get("academic_year") or "").strip(),
        section=(data.get("section") or "").strip(),
        student_id=(data.get("student_id") or "").strip(),
        phone=(data.get("phone") or "").strip(),
        is_active=True,
    )
    db.session.add(user)
    db.session.flush()
    notify_user(
        user.id,
        "Welcome to VVITU EventHub",
        "Your campus account is ready. Explore university-wide and branch-wise events now.",
        category="system",
        link="/events",
    )
    record_audit(user.id, "USER_REGISTER", "user", user.id, f"Registered as {requested_role}")
    db.session.commit()

    token = create_access_token(identity=str(user.id), additional_claims={"role": role_obj.name})
    return jsonify({"access_token": token, "user": user.to_dict()}), 201


@auth_bp.post("/login")
def login():
    limited = check_rate_limit(f"login:{request.remote_addr}", max_calls=25, window_seconds=60)
    if limited:
        return limited

    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    user = User.query.filter_by(email=email).first()
    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({"error": "Invalid email or password."}), 401
    if not user.is_active:
        return jsonify({"error": "This account has been deactivated by an administrator."}), 403

    role_name = user.role.name if user.role else ROLE_STUDENT
    token = create_access_token(identity=str(user.id), additional_claims={"role": role_name})
    record_audit(user.id, "USER_LOGIN", "user", user.id, f"Logged in ({role_name})")
    db.session.commit()
    return jsonify({"access_token": token, "user": user.to_dict()})


@auth_bp.post("/forgot-password")
def forgot_password():
    limited = check_rate_limit(f"forgot:{request.remote_addr}", max_calls=10, window_seconds=60)
    if limited:
        return limited

    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    user = User.query.filter_by(email=email).first()

    response = {
        "message": "If an account exists for that email, a password reset token has been generated."
    }
    if user:
        raw_token = secrets.token_urlsafe(24)
        user.reset_token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        user.reset_token_expires = datetime.now(timezone.utc) + timedelta(minutes=30)
        notify_user(
            user.id,
            "Password Reset Requested",
            "Use your reset token within 30 minutes to set a new password.",
            category="security",
            link="/forgot-password",
        )
        record_audit(user.id, "PASSWORD_RESET_REQUEST", "user", user.id, "Generated password reset token")
        db.session.commit()
        response["dev_reset_token"] = raw_token

    return jsonify(response)


@auth_bp.post("/reset-password")
def reset_password():
    data = request.get_json(silent=True) or {}
    token = (data.get("token") or "").strip()
    new_password = data.get("new_password") or ""

    if not token or len(new_password) < 6:
        return jsonify({"error": "Valid reset token and a password of at least 6 characters are required."}), 400

    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    user = User.query.filter_by(reset_token_hash=token_hash).first()
    if not user or not user.reset_token_expires:
        return jsonify({"error": "Invalid or expired reset token."}), 400

    expires = user.reset_token_expires
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < datetime.now(timezone.utc):
        return jsonify({"error": "Reset token has expired. Please request a new one."}), 400

    user.password_hash = generate_password_hash(new_password)
    user.reset_token_hash = None
    user.reset_token_expires = None
    record_audit(user.id, "PASSWORD_RESET_COMPLETE", "user", user.id, "Password updated via reset token")
    db.session.commit()
    return jsonify({"message": "Password reset successful. You can now sign in."})


@auth_bp.get("/me")
@jwt_required()
def get_me():
    user = current_db_user()
    if not user:
        return jsonify({"error": "User not found."}), 404
    return jsonify(user.to_dict())


@auth_bp.patch("/me")
@jwt_required()
def update_me():
    user = current_db_user()
    if not user:
        return jsonify({"error": "User not found."}), 404

    data = request.get_json(silent=True) or {}
    if "full_name" in data:
        name = (data.get("full_name") or "").strip()
        if len(name) < 2:
            return jsonify({"error": "Full name must be at least 2 characters."}), 400
        user.full_name = name
    if "phone" in data:
        user.phone = (data.get("phone") or "").strip()
    if "academic_year" in data:
        user.academic_year = (data.get("academic_year") or "").strip()
    if "section" in data:
        user.section = (data.get("section") or "").strip()
    if "student_id" in data:
        user.student_id = (data.get("student_id") or "").strip()
    if "department_id" in data:
        d_id = data.get("department_id")
        if d_id and not db.session.get(Department, int(d_id)):
            return jsonify({"error": "Invalid department."}), 400
        user.department_id = int(d_id) if d_id else None
    if "branch_id" in data:
        b_id = data.get("branch_id")
        if b_id and not db.session.get(Branch, int(b_id)):
            return jsonify({"error": "Invalid branch."}), 400
        user.branch_id = int(b_id) if b_id else None

    record_audit(user.id, "PROFILE_UPDATE", "user", user.id, "Updated profile details")
    db.session.commit()
    return jsonify(user.to_dict())


@auth_bp.post("/logout")
@jwt_required()
def logout():
    user = current_db_user()
    if user:
        record_audit(user.id, "USER_LOGOUT", "user", user.id, "User logged out")
        db.session.commit()
    return jsonify({"message": "Logged out successfully."})
