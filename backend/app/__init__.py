import logging
import os
from flask import Flask, send_from_directory
from werkzeug.exceptions import HTTPException

from app.config import Config
from app.extensions import cors, db, jwt, migrate, revoked_jtis
from app.utils.responses import error_response, success_response


def create_app(config_class=Config) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Configure structured logging without exposing sensitive credentials
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cors.init_app(
        app,
        resources={
            r"/api/*": {
                "origins": app.config["CORS_ORIGINS"],
                "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
                "allow_headers": ["Content-Type", "Authorization"],
            }
        },
        supports_credentials=False,
    )

    # Import models so SQLAlchemy/Flask-Migrate detects them
    from app import models  # noqa: F401

    # JWT callbacks
    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(_jwt_header, jwt_payload) -> bool:
        return jwt_payload.get("jti") in revoked_jtis

    @jwt.expired_token_loader
    def expired_token_callback(_jwt_header, _jwt_payload):
        return error_response("Session expired. Please log in again.", 401)

    @jwt.invalid_token_loader
    def invalid_token_callback(_reason):
        return error_response("Invalid authentication token.", 401)

    @jwt.unauthorized_loader
    def missing_token_callback(_reason):
        return error_response("Authentication token is required.", 401)

    @jwt.revoked_token_loader
    def revoked_token_callback(_jwt_header, _jwt_payload):
        return error_response("Session has been logged out.", 401)

    # Register Blueprints
    from app.routes.admin import admin_bp
    from app.routes.analytics import analytics_bp
    from app.routes.auth import auth_bp
    from app.routes.brands import brands_bp
    from app.routes.categories import categories_bp
    from app.routes.survey import survey_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(categories_bp)
    app.register_blueprint(brands_bp)
    app.register_blueprint(survey_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(admin_bp)

    @app.get("/api/health")
    def health_check():
        return success_response(
            data={"status": "healthy", "service": "brand-awareness-api"},
            message="API is running.",
        )

    @app.get("/api/uploads/<path:filename>")
    def serve_upload(filename: str):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    @app.errorhandler(404)
    def not_found(_err):
        return error_response("Requested resource was not found.", 404)

    @app.errorhandler(405)
    def method_not_allowed(_err):
        return error_response("HTTP method not allowed.", 405)

    @app.errorhandler(413)
    def payload_too_large(_err):
        return error_response("Uploaded file exceeds the 2 MB size limit.", 413)

    @app.errorhandler(500)
    def internal_error(_err):
        db.session.rollback()
        return error_response("An internal server error occurred.", 500)

    @app.errorhandler(Exception)
    def handle_unexpected_error(err):
        if isinstance(err, HTTPException):
            return err
        app.logger.exception("Unhandled server exception")
        db.session.rollback()
        return error_response("An unexpected server error occurred.", 500)

    return app
