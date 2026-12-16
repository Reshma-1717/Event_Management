from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from ..extensions import db
from ..models import Notification
from ..utils import current_db_user

notifications_bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")


@notifications_bp.get("")
@jwt_required()
def list_notifications():
    user = current_db_user()
    items = (
        Notification.query.filter_by(user_id=user.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )
    unread_count = Notification.query.filter_by(user_id=user.id, is_read=False).count()
    return jsonify({"items": [n.to_dict() for n in items], "unread_count": unread_count})


@notifications_bp.patch("/<int:notif_id>/read")
@jwt_required()
def mark_read(notif_id: int):
    user = current_db_user()
    notif = db.session.get(Notification, notif_id)
    if not notif or notif.user_id != user.id:
        return jsonify({"error": "Notification not found."}), 404
    notif.is_read = True
    db.session.commit()
    return jsonify(notif.to_dict())


@notifications_bp.post("/read-all")
@jwt_required()
def mark_all_read():
    user = current_db_user()
    Notification.query.filter_by(user_id=user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    return jsonify({"message": "All notifications marked as read."})
