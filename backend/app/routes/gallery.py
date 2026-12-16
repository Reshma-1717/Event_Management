from flask import Blueprint, current_app, jsonify, request

from ..extensions import db
from ..models import Event, EventGallery
from ..utils import (
    ORGANIZER_AND_UP_ROLES,
    current_db_user,
    record_audit,
    roles_required,
    save_validated_image,
)

gallery_bp = Blueprint("gallery", __name__, url_prefix="/api")


@gallery_bp.get("/gallery")
def list_gallery():
    event_id = request.args.get("event_id", type=int)
    department_id = request.args.get("department_id", type=int)
    query = EventGallery.query.join(Event)
    if event_id:
        query = query.filter(EventGallery.event_id == event_id)
    if department_id:
        query = query.filter(Event.organizing_department_id == department_id)
    items = query.order_by(EventGallery.created_at.desc()).all()
    return jsonify([g.to_dict() for g in items])


@gallery_bp.post("/events/<int:event_id>/gallery")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def upload_gallery_item(event_id: int):
    user = current_db_user()
    ev = db.session.get(Event, event_id)
    if not ev:
        return jsonify({"error": "Event not found."}), 404

    title = (request.form.get("title") or (request.get_json(silent=True) or {}).get("title") or ev.title).strip()
    caption = (request.form.get("caption") or (request.get_json(silent=True) or {}).get("caption") or "").strip()

    image_url = ""
    if "image" in request.files and request.files["image"].filename:
        try:
            image_url = save_validated_image(request.files["image"], current_app.config["UPLOAD_FOLDER"])
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
    else:
        json_data = request.get_json(silent=True) or {}
        image_url = (json_data.get("image_url") or "").strip()

    if not image_url:
        return jsonify({"error": "Please upload an image file or provide an image URL."}), 400

    item = EventGallery(
        event_id=ev.id,
        title=title,
        image_url=image_url,
        caption=caption,
        uploaded_by_id=user.id,
    )
    db.session.add(item)
    record_audit(user.id, "GALLERY_ADD", "event", ev.id, f"Added photo '{title}'")
    db.session.commit()
    return jsonify(item.to_dict()), 201


@gallery_bp.delete("/gallery/<int:item_id>")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def delete_gallery_item(item_id: int):
    user = current_db_user()
    item = db.session.get(EventGallery, item_id)
    if not item:
        return jsonify({"error": "Gallery item not found."}), 404
    db.session.delete(item)
    record_audit(user.id, "GALLERY_DELETE", "gallery", item_id, f"Deleted gallery item {item_id}")
    db.session.commit()
    return "", 204
