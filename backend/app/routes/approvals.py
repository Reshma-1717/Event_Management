from flask import Blueprint, jsonify, request

from ..extensions import db
from ..models import Approval, Event
from ..utils import FACULTY_AND_ADMIN_ROLES, current_db_user, roles_required

approvals_bp = Blueprint("approvals", __name__, url_prefix="/api/approvals")

VALID_REVIEW_ACTIONS = {"approved", "rejected", "changes_requested"}


@approvals_bp.get("")
@roles_required(*FACULTY_AND_ADMIN_ROLES)
def list_approval_queue():
    status = (request.args.get("status") or "pending_approval").strip()
    query = Event.query
    if status != "all":
        query = query.filter(Event.status == status)
    events = query.order_by(Event.updated_at.desc()).all()
    return jsonify([e.to_dict(include_approvals=True) for e in events])


@approvals_bp.post("/<int:event_id>/review")
@roles_required(*FACULTY_AND_ADMIN_ROLES)
def review_event(event_id: int):
    event = db.session.get(Event, event_id)
    if not event:
        return jsonify({"error": "Event not found."}), 404

    if event.status not in {"pending_approval", "changes_requested", "draft"}:
        return jsonify({"error": f"Event in '{event.status}' state cannot be reviewed."}), 400

    data = request.get_json(silent=True) or {}
    action = (data.get("action") or "").strip()
    remarks = (data.get("remarks") or "").strip()

    if action not in VALID_REVIEW_ACTIONS:
        return jsonify({"error": "Review action must be 'approved', 'rejected', or 'changes_requested'."}), 400

    if action in {"rejected", "changes_requested"} and len(remarks) < 3:
        return jsonify({"error": "Please provide remarks explaining why changes or rejection were issued."}), 400

    reviewer = current_db_user()
    event.approved_by_id = reviewer.id if action == "approved" else None
    event.approval_remarks = remarks

    if action == "approved" and data.get("publish_immediately"):
        target_status = (data.get("target_status") or "registration_open").strip()
        event.status = target_status if target_status in {"published", "registration_open"} else "registration_open"
    else:
        event.status = action

    db.session.add(
        Approval(
            event_id=event.id,
            reviewer_id=reviewer.id,
            action=action,
            remarks=remarks or ("Approved by faculty coordinator." if action == "approved" else ""),
        )
    )
    db.session.commit()
    return jsonify(event.to_dict(include_approvals=True))
