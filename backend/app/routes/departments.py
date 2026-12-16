from flask import Blueprint, jsonify, request

from ..extensions import db
from ..models import Branch, Department, EventCategory, Role
from ..utils import ADMIN_ROLES, current_db_user, record_audit, roles_required

dept_bp = Blueprint("departments", __name__, url_prefix="/api")


@dept_bp.get("/departments")
def list_departments():
    include_inactive = request.args.get("include_inactive", "false").lower() == "true"
    query = Department.query
    if not include_inactive:
        query = query.filter_by(is_active=True)
    depts = query.order_by(Department.code.asc()).all()
    return jsonify([d.to_dict() for d in depts])


@dept_bp.post("/departments")
@roles_required(*ADMIN_ROLES)
def create_department():
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").strip().upper()
    name = (data.get("name") or "").strip()
    if not code or not name:
        return jsonify({"error": "Department code and name are required."}), 400
    if Department.query.filter((Department.code == code) | (Department.name == name)).first():
        return jsonify({"error": "Department with this code or name already exists."}), 409

    dept = Department(
        code=code,
        name=name,
        hod_name=(data.get("hod_name") or "").strip(),
        chapter_name=(data.get("chapter_name") or "").strip(),
        flagship_fest=(data.get("flagship_fest") or "").strip(),
        is_active=True,
    )
    db.session.add(dept)
    db.session.flush()

    branch_name = (data.get("default_branch_name") or "").strip()
    if branch_name:
        db.session.add(Branch(department_id=dept.id, code=f"{code}-CORE", name=branch_name, is_active=True))

    actor = current_db_user()
    record_audit(actor.id if actor else None, "DEPARTMENT_CREATE", "department", dept.id, f"Created {code}")
    db.session.commit()
    return jsonify(dept.to_dict()), 201


@dept_bp.patch("/departments/<int:dept_id>")
@roles_required(*ADMIN_ROLES)
def update_department(dept_id: int):
    dept = db.session.get(Department, dept_id)
    if not dept:
        return jsonify({"error": "Department not found."}), 404

    data = request.get_json(silent=True) or {}
    for field in ("name", "hod_name", "chapter_name", "flagship_fest"):
        if field in data:
            setattr(dept, field, (data.get(field) or "").strip())
    if "code" in data and data.get("code"):
        dept.code = data["code"].strip().upper()
    if "is_active" in data:
        dept.is_active = bool(data["is_active"])

    actor = current_db_user()
    record_audit(actor.id if actor else None, "DEPARTMENT_UPDATE", "department", dept.id, f"Updated {dept.code}")
    db.session.commit()
    return jsonify(dept.to_dict())


@dept_bp.post("/departments/<int:dept_id>/branches")
@roles_required(*ADMIN_ROLES)
def add_branch(dept_id: int):
    dept = db.session.get(Department, dept_id)
    if not dept:
        return jsonify({"error": "Department not found."}), 404
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").strip().upper()
    name = (data.get("name") or "").strip()
    if not code or not name:
        return jsonify({"error": "Branch code and name are required."}), 400
    if Branch.query.filter_by(code=code).first():
        return jsonify({"error": "Branch code already exists."}), 409

    branch = Branch(department_id=dept.id, code=code, name=name, is_active=True)
    db.session.add(branch)
    actor = current_db_user()
    record_audit(actor.id if actor else None, "BRANCH_CREATE", "branch", code, f"Added branch to {dept.code}")
    db.session.commit()
    return jsonify(branch.to_dict()), 201


@dept_bp.get("/categories")
def list_categories():
    cats = EventCategory.query.order_by(EventCategory.id.asc()).all()
    return jsonify([c.to_dict() for c in cats])


@dept_bp.get("/roles")
def list_roles():
    roles = Role.query.order_by(Role.id.asc()).all()
    return jsonify([r.to_dict() for r in roles])
