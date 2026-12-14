from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, send_from_directory

from .config import Config
from .extensions import cors, db, jwt
from .routes.approvals import approvals_bp
from .routes.auth import auth_bp
from .routes.departments import dept_bp
from .routes.events import events_bp
from .routes.public import public_bp
from .seed import seed_basics

load_dotenv()


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    jwt.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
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

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dept_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(approvals_bp)

    dist_dir = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if dist_dir.exists():
        @app.get("/")
        def serve_spa_root():
            return send_from_directory(str(dist_dir), "index.html")

        @app.get("/<path:path>")
        def serve_spa_routes(path: str):
            if path.startswith("api/"):
                return jsonify({"error": "Endpoint not found."}), 404
            target = dist_dir / path
            if target.exists() and target.is_file():
                return send_from_directory(str(dist_dir), path)
            return send_from_directory(str(dist_dir), "index.html")

    with app.app_context():
        db.create_all()
        if not app.config.get("TESTING"):
            seed_basics()

    return app
