"""Security guards: public read-only demo enforcement and CSRF protection."""

import hmac
import secrets
from flask import current_app, jsonify, render_template, request, session

WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _wants_json() -> bool:
    """Return True if the request targets an API/health endpoint or prefers JSON."""
    return request.path.startswith(("/api/", "/health/")) or (
        request.accept_mimetypes.best == "application/json"
    )


def get_csrf_token() -> str:
    """Return the per-session CSRF token, creating one if needed."""
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def enforce_request_security():
    """Block mutations in DEMO_MODE and validate CSRF tokens on local write requests."""
    if request.method not in WRITE_METHODS:
        return None

    if current_app.config.get("DEMO_MODE"):
        msg = "Public Demo (Read-Only): creating, editing, or deleting records is disabled."
        if _wants_json():
            return jsonify({"ok": False, "error": msg}), 403
        return render_template("errors/403.html", message=msg), 403

    if current_app.config.get("CSRF_ENABLED", True):
        expected = session.get("_csrf_token", "")
        supplied = (
            request.form.get("csrf_token")
            or request.headers.get("X-CSRFToken")
            or ""
        )
        if not expected or not supplied or not hmac.compare_digest(expected, supplied):
            msg = "Invalid or missing CSRF token. Refresh the page and try again."
            if _wants_json():
                return jsonify({"ok": False, "error": msg}), 403
            return render_template("errors/403.html", message=msg), 403

    return None
