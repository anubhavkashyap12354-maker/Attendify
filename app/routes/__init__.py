"""Blueprint registration for the Attendance Management System."""

from flask import Flask


def register_blueprints(app: Flask) -> None:
    """Import and register all route blueprints on the Flask application."""
    from app.routes.main import main_bp
    from app.routes.students import students_bp
    from app.routes.subjects import subjects_bp
    from app.routes.attendance import attendance_bp
    from app.routes.reports import reports_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(students_bp, url_prefix="/students")
    app.register_blueprint(subjects_bp, url_prefix="/subjects")
    app.register_blueprint(attendance_bp, url_prefix="/attendance")
    app.register_blueprint(reports_bp, url_prefix="/reports")
