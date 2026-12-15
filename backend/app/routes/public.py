from flask import Blueprint, jsonify

from ..models import Department, Role, User
from ..utils import ROLE_STUDENT

public_bp = Blueprint("public", __name__, url_prefix="/api")

VVITU_INFO = {
    "university_name": "Vasireddy Venkatadri International Technological University (VVITU)",
    "short_name": "VVITU",
    "founded_year": 2007,
    "location": "Namburu, Pedakakani Mandal, Guntur District, Andhra Pradesh - 522508",
    "milestone": "Phase 1 Foundation - Campus Auth & Department Setup",
}


@public_bp.get("/health")
def health():
    return jsonify({"status": "ok", "service": "vvitu-eventhub"})


@public_bp.get("/public/overview")
def public_overview():
    departments_count = Department.query.filter_by(is_active=True).count()
    students_count = User.query.join(Role).filter(Role.name == ROLE_STUDENT).count()

    return jsonify(
        {
            "stats": {
                "departments": departments_count,
                "students": students_count,
            },
            "about": VVITU_INFO,
        }
    )
