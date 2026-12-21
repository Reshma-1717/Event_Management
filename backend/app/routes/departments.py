from flask import Blueprint, jsonify, request
from pymongo import ASCENDING

from ..extensions import get_db
from ..models import (
    COL_BRANCHES,
    COL_CATEGORIES,
    COL_DEPARTMENTS,
    COL_ROLES,
    next_seq,
    serialize_branch,
    serialize_category,
    serialize_department,
    serialize_role,
    utcnow,
)
from ..utils import ADMIN_ROLES, current_db_user, record_audit, roles_required

dept_bp = Blueprint("departments", __name__, url_prefix="/api")


# Return active (or all) VVITU academic departments along with their nested branches.
@dept_bp.get("/departments")
def list_departments():
    db = get_db()
    include_inactive = request.args.get("include_inactive", "false").lower() == "true"
    filt = {} if include_inactive else {"is_active": True}
    depts = list(db[COL_DEPARTMENTS].find(filt).sort("code", ASCENDING))
    branches_by_dept: dict[int, list[dict]] = {}
    for br in db[COL_BRANCHES].find().sort("id", ASCENDING):
        branches_by_dept.setdefault(br["department_id"], []).append(br)
    return jsonify([serialize_department(d, branches_by_dept.get(d["id"], []), db) for d in depts])


# Create a new department and optional default branch for VVITU administrators.
@dept_bp.post("/departments")
@roles_required(*ADMIN_ROLES)
def create_department():
    db = get_db()
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").strip().upper()
    name = (data.get("name") or "").strip()
    if not code or not name:
        return jsonify({"error": "Department code and name are required."}), 400
    if db[COL_DEPARTMENTS].find_one({"$or": [{"code": code}, {"name": name}]}):
        return jsonify({"error": "Department with this code or name already exists."}), 409

    dept = {
        "id": next_seq(COL_DEPARTMENTS, db),
        "code": code,
        "name": name,
        "hod_name": (data.get("hod_name") or "").strip(),
        "chapter_name": (data.get("chapter_name") or "").strip(),
        "flagship_fest": (data.get("flagship_fest") or "").strip(),
        "is_active": True,
        "created_at": utcnow(),
    }
    db[COL_DEPARTMENTS].insert_one(dept)

    branch_name = (data.get("default_branch_name") or "").strip()
    if branch_name:
        db[COL_BRANCHES].insert_one(
            {
                "id": next_seq(COL_BRANCHES, db),
                "department_id": dept["id"],
                "code": f"{code}-CORE",
                "name": branch_name,
                "is_active": True,
            }
        )

    actor = current_db_user()
    record_audit(actor["id"] if actor else None, "DEPARTMENT_CREATE", "department", dept["id"], f"Created {code}")
    return jsonify(serialize_department(dept, mdb=db)), 201


# Update department metadata, HOD name, chapter, flagship fest, or active status.
@dept_bp.patch("/departments/<int:dept_id>")
@roles_required(*ADMIN_ROLES)
def update_department(dept_id: int):
    db = get_db()
    dept = db[COL_DEPARTMENTS].find_one({"id": dept_id})
    if not dept:
        return jsonify({"error": "Department not found."}), 404

    data = request.get_json(silent=True) or {}
    updates: dict = {}
    for field in ("name", "hod_name", "chapter_name", "flagship_fest"):
        if field in data:
            updates[field] = (data.get(field) or "").strip()
    if "code" in data and data.get("code"):
        updates["code"] = data["code"].strip().upper()
    if "is_active" in data:
        updates["is_active"] = bool(data["is_active"])

    if updates:
        db[COL_DEPARTMENTS].update_one({"id": dept_id}, {"$set": updates})
        dept.update(updates)

    actor = current_db_user()
    record_audit(actor["id"] if actor else None, "DEPARTMENT_UPDATE", "department", dept["id"], f"Updated {dept['code']}")
    return jsonify(serialize_department(dept, mdb=db))


# Add a new degree branch under an existing VVITU academic department.
@dept_bp.post("/departments/<int:dept_id>/branches")
@roles_required(*ADMIN_ROLES)
def add_branch(dept_id: int):
    db = get_db()
    dept = db[COL_DEPARTMENTS].find_one({"id": dept_id})
    if not dept:
        return jsonify({"error": "Department not found."}), 404
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").strip().upper()
    name = (data.get("name") or "").strip()
    if not code or not name:
        return jsonify({"error": "Branch code and name are required."}), 400
    if db[COL_BRANCHES].find_one({"code": code}):
        return jsonify({"error": "Branch code already exists."}), 409

    branch = {
        "id": next_seq(COL_BRANCHES, db),
        "department_id": dept["id"],
        "code": code,
        "name": name,
        "is_active": True,
    }
    db[COL_BRANCHES].insert_one(branch)
    actor = current_db_user()
    record_audit(actor["id"] if actor else None, "BRANCH_CREATE", "branch", code, f"Added branch to {dept['code']}")
    return jsonify(serialize_branch(branch)), 201


# Return all configured VVITU event categories ordered by ID.
@dept_bp.get("/categories")
def list_categories():
    cats = list(get_db()[COL_CATEGORIES].find().sort("id", ASCENDING))
    return jsonify([serialize_category(c) for c in cats])


# Return all platform RBAC role definitions ordered by ID.
@dept_bp.get("/roles")
def list_roles():
    roles = list(get_db()[COL_ROLES].find().sort("id", ASCENDING))
    return jsonify([serialize_role(r) for r in roles])
