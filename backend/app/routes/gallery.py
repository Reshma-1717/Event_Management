from flask import Blueprint, current_app, jsonify, request
from pymongo import DESCENDING

from ..cache import cache_get, cache_set, invalidate_db_cache
from ..extensions import get_db
from ..models import (
    COL_DEPARTMENTS,
    COL_EVENTS,
    COL_GALLERIES,
    id_map,
    next_seq,
    serialize_gallery,
    utcnow,
)
from ..utils import (
    ORGANIZER_AND_UP_ROLES,
    current_db_user,
    record_audit,
    roles_required,
    save_validated_image,
)

gallery_bp = Blueprint("gallery", __name__, url_prefix="/api")


# List uploaded event highlight photos optionally filtered by event or department.
@gallery_bp.get("/gallery")
def list_gallery():
    db = get_db()
    event_id = request.args.get("event_id", type=int)
    department_id = request.args.get("department_id", type=int)
    cache_key = f"gallery:{event_id}:{department_id}"
    cached = cache_get(db, cache_key)
    if cached is not None:
        resp = jsonify(cached)
        resp.headers["Cache-Control"] = "public, max-age=30"
        return resp

    filt: dict = {}
    if event_id:
        filt["event_id"] = event_id
    if department_id:
        matching_ids = [
            ev["id"] for ev in db[COL_EVENTS].find({"organizing_department_id": department_id}, {"id": 1})
        ]
        if event_id:
            if event_id not in matching_ids:
                return jsonify([])
        else:
            filt["event_id"] = {"$in": matching_ids}

    items = list(db[COL_GALLERIES].find(filt).sort("created_at", DESCENDING))
    ev_map = id_map(COL_EVENTS, db)
    dept_map = id_map(COL_DEPARTMENTS, db)
    payload = [serialize_gallery(g, ev_map, dept_map, db) for g in items]
    cache_set(db, cache_key, payload, ttl_seconds=45.0)
    resp = jsonify(payload)
    resp.headers["Cache-Control"] = "public, max-age=30"
    return resp


# Validate and attach a new highlight photo to an event gallery.
@gallery_bp.post("/events/<int:event_id>/gallery")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def upload_gallery_item(event_id: int):
    db = get_db()
    user = current_db_user()
    ev = db[COL_EVENTS].find_one({"id": event_id})
    if not ev:
        return jsonify({"error": "Event not found."}), 404

    title = (request.form.get("title") or (request.get_json(silent=True) or {}).get("title") or ev["title"]).strip()
    caption = (request.form.get("caption") or (request.get_json(silent=True) or {}).get("caption") or "").strip()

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

    item = {
        "id": next_seq(COL_GALLERIES, db),
        "event_id": ev["id"],
        "title": title,
        "image_url": image_url,
        "caption": caption,
        "uploaded_by_id": user["id"],
        "created_at": utcnow(),
    }
    db[COL_GALLERIES].insert_one(item)
    invalidate_db_cache(db)
    record_audit(user["id"], "GALLERY_ADD", "event", ev["id"], f"Added photo '{title}'")
    return jsonify(serialize_gallery(item, mdb=db)), 201


# Delete a specific gallery photo entry and record an audit log.
@gallery_bp.delete("/gallery/<int:item_id>")
@roles_required(*ORGANIZER_AND_UP_ROLES)
def delete_gallery_item(item_id: int):
    db = get_db()
    user = current_db_user()
    item = db[COL_GALLERIES].find_one({"id": item_id})
    if not item:
        return jsonify({"error": "Gallery item not found."}), 404
    db[COL_GALLERIES].delete_one({"id": item_id})
    invalidate_db_cache(db)
    record_audit(user["id"], "GALLERY_DELETE", "gallery", item_id, f"Deleted gallery item {item_id}")
    return "", 204
