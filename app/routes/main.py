"""Dashboard, analytics JSON endpoints, and database health-check routes."""

from flask import Blueprint, current_app, jsonify, render_template, request
from app.analytics import (
    get_attendance_trend,
    get_department_comparison,
    get_kpi_metrics,
    get_status_distribution,
    get_subject_performance,
)
from app.db import fetch_all, public_health_payload, test_db_connection

main_bp = Blueprint("main", __name__)


def _require_ready_db():
    """Return (db_status, error_response_or_None) for analytics API endpoints."""
    db_status = test_db_connection()
    if not (db_status["ok"] and db_status["schema_ready"]):
        return db_status, (
            jsonify({"ok": False, "error": db_status["error"] or "Database is not ready."}),
            503,
        )
    return db_status, None


@main_bp.route("/")
def dashboard():
    """Render the Graphite Ember college attendance analytics dashboard."""
    db_status = test_db_connection()
    threshold = current_app.config["ATTENDANCE_THRESHOLD"]
    metrics = {
        "total_students": 0,
        "registered_students": 0,
        "total_subjects": 0,
        "total_faculty": 0,
        "total_sessions": 0,
        "overall_pct": 0.0,
        "students_below_threshold": 0,
        "low_attendance_count": 0,
        "trend_delta_pct": None,
        "trend_note": None,
    }
    subject_overview = []
    low_attendance_alerts = []
    recent_records = []
    available_semesters = []

    if db_status["ok"] and db_status["schema_ready"]:
        metrics = get_kpi_metrics(threshold)
        subject_overview = get_subject_performance(threshold)["subjects"]
        dept_data = get_department_comparison()
        available_semesters = dept_data["available_semesters"]

        low_attendance_alerts = fetch_all(
            """
            SELECT
                s.roll_number,
                s.full_name AS student_name,
                sub.subject_code,
                COUNT(a.attendance_id) AS total_classes,
                SUM(CASE WHEN a.status IN ('PRESENT', 'LATE', 'EXCUSED') THEN 1 ELSE 0 END) AS attended_classes,
                ROUND(
                    100.0 * SUM(CASE WHEN a.status IN ('PRESENT', 'LATE', 'EXCUSED') THEN 1 ELSE 0 END)
                    / COUNT(a.attendance_id),
                    1
                ) AS attendance_pct
            FROM attendance a
            INNER JOIN students s ON a.student_id = s.student_id
            INNER JOIN subjects sub ON a.subject_id = sub.subject_id
            GROUP BY s.student_id, s.roll_number, s.full_name, sub.subject_id, sub.subject_code
            HAVING attendance_pct < %s
            ORDER BY attendance_pct ASC, s.roll_number
            """,
            (threshold,),
        )

        recent_records = fetch_all(
            """
            SELECT
                a.attendance_date,
                a.session_slot,
                s.roll_number,
                s.full_name AS student_name,
                sub.subject_code,
                a.status
            FROM attendance a
            INNER JOIN students s ON a.student_id = s.student_id
            INNER JOIN subjects sub ON a.subject_id = sub.subject_id
            ORDER BY a.attendance_date DESC, a.attendance_id DESC
            LIMIT 8
            """
        )

    return render_template(
        "dashboard.html",
        db_status=db_status,
        metrics=metrics,
        subject_overview=subject_overview,
        low_attendance_alerts=low_attendance_alerts,
        recent_records=recent_records,
        available_semesters=available_semesters,
        threshold=threshold,
    )


@main_bp.route("/health/db")
def health_db():
    """Return a JSON diagnostic report of MySQL connectivity (redacted in prod/demo)."""
    status = test_db_connection()
    http_code = 200 if (status["ok"] and status["schema_ready"]) else 503
    return jsonify(public_health_payload(status)), http_code


@main_bp.route("/api/analytics/dashboard")
def api_analytics_dashboard():
    """Return initial dataset for all four interactive dashboard charts."""
    _status, err = _require_ready_db()
    if err:
        return err

    threshold = current_app.config["ATTENDANCE_THRESHOLD"]
    granularity = request.args.get("granularity", "daily").lower()
    semester = request.args.get("semester", type=int)
    subject_id = request.args.get("subject_id", type=int)

    return jsonify(
        {
            "ok": True,
            "threshold": threshold,
            "kpis": get_kpi_metrics(threshold),
            "trend": get_attendance_trend(granularity),
            "departments": get_department_comparison(semester),
            "distribution": get_status_distribution(),
            "subjects": get_subject_performance(threshold, subject_id),
        }
    )


@main_bp.route("/api/analytics/trend")
def api_analytics_trend():
    """Return daily, weekly, or monthly attendance trend series from MySQL."""
    _status, err = _require_ready_db()
    if err:
        return err

    granularity = request.args.get("granularity", "daily").lower()
    return jsonify({"ok": True, **get_attendance_trend(granularity)})


@main_bp.route("/api/analytics/departments")
def api_analytics_departments():
    """Return department attendance comparison optionally filtered by semester."""
    _status, err = _require_ready_db()
    if err:
        return err

    semester = request.args.get("semester", type=int)
    return jsonify({"ok": True, **get_department_comparison(semester)})


@main_bp.route("/api/analytics/subjects")
def api_analytics_subjects():
    """Return subject performance comparison optionally filtered by subject_id."""
    _status, err = _require_ready_db()
    if err:
        return err

    threshold = current_app.config["ATTENDANCE_THRESHOLD"]
    subject_id = request.args.get("subject_id", type=int)
    return jsonify({"ok": True, **get_subject_performance(threshold, subject_id)})
