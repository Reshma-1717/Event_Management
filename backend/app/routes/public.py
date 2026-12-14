from flask import Blueprint, jsonify

from ..models import Department, Event, EventCategory, Role, User
from ..utils import PUBLIC_EVENT_STATUSES, ROLE_STUDENT

public_bp = Blueprint("public", __name__, url_prefix="/api")

VVITU_INFO = {
    "university_name": "Vasireddy Venkatadri International Technological University (VVITU)",
    "short_name": "VVITU",
    "founded_year": 2007,
    "location": "Namburu, Pedakakani Mandal, Guntur District, Andhra Pradesh - 522508",
    "milestone": "Phase 2 - Events & Approval Workflow",
}


@public_bp.get("/health")
def health():
    return jsonify({"status": "ok", "service": "vvitu-eventhub"})


@public_bp.get("/public/overview")
def public_overview():
    departments_count = Department.query.filter_by(is_active=True).count()
    students_count = User.query.join(Role).filter(Role.name == ROLE_STUDENT).count()
    events_count = Event.query.filter(Event.status.in_(PUBLIC_EVENT_STATUSES)).count()
    categories_count = EventCategory.query.filter_by(is_active=True).count()

    return jsonify(
        {
            "stats": {
                "departments": departments_count,
                "students": students_count,
                "events": events_count,
                "categories": categories_count,
            },
            "about": VVITU_INFO,
        }
    )
