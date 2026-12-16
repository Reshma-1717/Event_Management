import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, send_from_directory

from .config import Config
from .extensions import cors, db, jwt, migrate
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


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db, directory=str(Path(__file__).resolve().parents[2] / "migrations"))
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}, r"/uploads/*": {"origins": "*"}},
        supports_credentials=True,
    )

    @jwt.unauthorized_loader
    def missing_token(_reason: str):
        return jsonify({"error": "Authentication token is required."}), 401

    @jwt.invalid_token_loader
    def invalid_token(_reason: str):
        return jsonify({"error": "Invalid authentication token."}), 401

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

    @app.get("/uploads/<path:filename>")
    def serve_upload(filename: str):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    dist_dir = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if dist_dir.exists():
        @app.get("/")
        def serve_spa_root():
            return send_from_directory(str(dist_dir), "index.html")

        @app.get("/<path:path>")
        def serve_spa_routes(path: str):
            if path.startswith("api/") or path.startswith("uploads/"):
                return jsonify({"error": "Endpoint not found."}), 404
            target = dist_dir / path
            if target.exists() and target.is_file():
                return send_from_directory(str(dist_dir), path)
            return send_from_directory(str(dist_dir), "index.html")

    @app.cli.command("seed")
    def seed_command():
        """Seed VVITU roles, departments, categories, demo accounts, and campus events."""
        db.create_all()
        seed_all()
        print("VVITU EventHub database seeded.")

    with app.app_context():
        db.create_all()
        if not app.config.get("TESTING"):
            ensure_schema_and_sync()

    return app


app = create_app()
