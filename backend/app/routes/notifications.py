from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required
from pymongo import DESCENDING

from ..extensions import get_db
from ..models import COL_NOTIFICATIONS, serialize_notification
from ..utils import current_db_user

notifications_bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")


# Fetch the latest 50 notifications and unread count for the authenticated user.
@notifications_bp.get("")
@jwt_required()
def list_notifications():
    db = get_db()
    user = current_db_user()
    items = list(
        db[COL_NOTIFICATIONS]
        .find({"user_id": user["id"]})
        .sort([("created_at", DESCENDING), ("id", DESCENDING)])
        .limit(50)
    )
    unread_count = db[COL_NOTIFICATIONS].count_documents({"user_id": user["id"], "is_read": False})
    return jsonify({"items": [serialize_notification(n) for n in items], "unread_count": unread_count})


# Mark a single user notification as read by ID.
@notifications_bp.patch("/<int:notif_id>/read")
@jwt_required()
def mark_read(notif_id: int):
    db = get_db()
    user = current_db_user()
    notif = db[COL_NOTIFICATIONS].find_one({"id": notif_id})
    if not notif or notif["user_id"] != user["id"]:
        return jsonify({"error": "Notification not found."}), 404
    db[COL_NOTIFICATIONS].update_one({"id": notif_id}, {"$set": {"is_read": True}})
    notif["is_read"] = True
    return jsonify(serialize_notification(notif))


# Mark all unread notifications for the logged-in user as read.
@notifications_bp.post("/read-all")
@jwt_required()
def mark_all_read():
    db = get_db()
    user = current_db_user()
    db[COL_NOTIFICATIONS].update_many({"user_id": user["id"], "is_read": False}, {"$set": {"is_read": True}})
    return jsonify({"message": "All notifications marked as read."})
