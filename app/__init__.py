"""Attendance Management System Flask application factory."""

from flask import Flask, jsonify, render_template, request
from config import Config
from app.db import close_db
from app.routes import register_blueprints


def create_app(config_object: type[Config] | str = Config) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(config_object)

    app.teardown_appcontext(close_db)
    register_blueprints(app)
    _register_error_handlers(app)

    return app


def _register_error_handlers(app: Flask) -> None:
    """Register clean HTTP 404 and 500 handlers."""

    @app.errorhandler(404)
    def handle_not_found(_error):
        if request.path.startswith("/health/"):
            return jsonify({"error": "Endpoint not found"}), 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def handle_server_error(_error):
        if request.path.startswith("/health/"):
            return jsonify({"error": "Internal server error"}), 500
        return render_template("errors/500.html"), 500
