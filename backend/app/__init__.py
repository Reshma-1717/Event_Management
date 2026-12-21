import os
import sys
import threading
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, send_from_directory

from .config import Config
from .extensions import cors, init_mongo, jwt
from .models import ensure_indexes
from .routes.auth import auth_bp
from .routes.departments import dept_bp
from .routes.events import events_bp
from .routes.faculty_admin import faculty_admin_bp
from .routes.gallery import gallery_bp
from .routes.notifications import notifications_bp
from .routes.organizer import organizer_bp
from .routes.public import public_bp
from .routes.registrations import registrations_bp
from .seed import ensure_schema_and_sync, seed_all

load_dotenv()


# Create and configure the Flask application, MongoDB connection, JWT handlers, blueprints, and SPA routes.
def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    mdb = init_mongo(app)
    jwt.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}, r"/uploads/*": {"origins": "*"}},
        supports_credentials=True,
    )

    # Return JSON 401 when a protected endpoint is called without a JWT token.
    @jwt.unauthorized_loader
    def missing_token(_reason: str):
        return jsonify({"error": "Authentication token is required."}), 401

    # Return JSON 401 when a submitted JWT signature or format is invalid.
    @jwt.invalid_token_loader
    def invalid_token(_reason: str):
        return jsonify({"error": "Invalid authentication token."}), 401

    # Return JSON 401 when an authenticated user's JWT has expired.
    @jwt.expired_token_loader
    def expired_token(_jwt_header, _jwt_payload):
        return jsonify({"error": "Session expired. Please sign in again."}), 401

    for bp in (
        public_bp,
        auth_bp,
        dept_bp,
        events_bp,
        registrations_bp,
        organizer_bp,
        faculty_admin_bp,
        notifications_bp,
        gallery_bp,
    ):
        app.register_blueprint(bp)

    # Serve validated uploaded event images from the local uploads directory.
    @app.get("/uploads/<path:filename>")
    def serve_upload(filename: str):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename, max_age=604800)

    dist_dir = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if dist_dir.exists():
        # Serve the built React single-page application entry HTML at the root URL.
        @app.get("/")
        def serve_spa_root():
            return send_from_directory(str(dist_dir), "index.html", max_age=0)

        # Serve static frontend assets or fall back to index.html for React Router client routes.
        @app.get("/<path:path>")
        def serve_spa_routes(path: str):
            if path.startswith("api/") or path.startswith("uploads/"):
                return jsonify({"error": "Endpoint not found."}), 404
            target = dist_dir / path
            if target.exists() and target.is_file():
                lower = path.lower()
                if lower.endswith((".js", ".css")):
                    cache_age = 31536000
                elif lower.endswith((".png", ".jpg", ".jpeg", ".webp", ".svg", ".ico")):
                    cache_age = 604800
                else:
                    cache_age = 0
                return send_from_directory(str(dist_dir), path, max_age=cache_age)
            return send_from_directory(str(dist_dir), "index.html", max_age=0)

    # Register CLI command `flask --app backend.app seed` to initialize MongoDB indexes and demo data.
    @app.cli.command("seed")
    def seed_command():
        """Seed VVITU roles, departments, categories, demo accounts, and campus events."""
        ensure_indexes(mdb)
        seed_all(mdb)
        print("VVITU EventHub MongoDB database seeded.")

    with app.app_context():
        ensure_indexes(mdb)
        if not app.config.get("TESTING"):
            ensure_schema_and_sync(mdb)

    # Pre-warm MongoDB read caches asynchronously in production so first tab clicks respond in milliseconds.
    if not app.config.get("TESTING"):
        # Warm public overview, departments, categories, and event catalog routes in a daemon thread.
        def _warm_cache():
            try:
                tc = app.test_client()
                for path in ("/api/public/overview", "/api/departments", "/api/categories", "/api/events?per_page=50&sort=date_asc", "/api/gallery"):
                    tc.get(path)
            except Exception:
                pass

        threading.Thread(target=_warm_cache, daemon=True).start()

    return app


app = create_app() if ("pytest" not in sys.modules and os.getenv("VVITU_SKIP_GLOBAL_APP") != "1") else None
