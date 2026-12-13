"""Attendance Management System Flask application factory."""

from flask import Flask, jsonify, render_template, request
from config import Config, INSECURE_SECRET_KEYS
from app.db import close_db
from app.routes import register_blueprints
from app.security import enforce_request_security, get_csrf_token


def create_app(config_object: type[Config] | str = Config) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(config_object)

    _validate_runtime_security(app)

    app.teardown_appcontext(close_db)
    app.before_request(enforce_request_security)
    app.jinja_env.globals["csrf_token"] = get_csrf_token

    @app.context_processor
    def inject_mode_context():
        return {"demo_mode": bool(app.config.get("DEMO_MODE"))}

    register_blueprints(app)
    _register_error_handlers(app)

    return app


def _validate_runtime_security(app: Flask) -> None:
    """Fail safely when SECRET_KEY is missing or insecure in production/demo mode."""
    if app.testing:
        return
    is_prod_or_demo = (
        app.config.get("APP_ENV") == "production" or app.config.get("DEMO_MODE")
    )
    if is_prod_or_demo and app.config.get("SECRET_KEY", "") in INSECURE_SECRET_KEYS:
        raise RuntimeError(
            "SECRET_KEY must be set to a strong, non-default secret in production or DEMO_MODE."
        )


def _register_error_handlers(app: Flask) -> None:
    """Register clean HTTP 403, 404, and 500 handlers."""

    def _wants_json() -> bool:
        return request.path.startswith(("/health/", "/api/"))

    @app.errorhandler(403)
    def handle_forbidden(_error):
        if _wants_json():
            return jsonify({"ok": False, "error": "Forbidden"}), 403
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def handle_not_found(_error):
        if _wants_json():
            return jsonify({"ok": False, "error": "Endpoint not found"}), 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def handle_server_error(_error):
        if _wants_json():
            return jsonify({"ok": False, "error": "Internal server error"}), 500
        return render_template("errors/500.html"), 500
