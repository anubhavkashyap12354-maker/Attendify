"""Attendance analytics, shortage alerts, and CSV export routes."""

import csv
import io
from flask import Blueprint, Response, current_app, render_template, request
from app.db import fetch_all, test_db_connection

reports_bp = Blueprint("reports", __name__)


def _query_report_rows(department_id: str, subject_id: str, shortage_only: bool, threshold: float):
    """Fetch aggregated student-subject attendance percentages."""
    clauses = ["s.is_active = 1"]
    params: list[object] = []

    if department_id.isdigit():
        clauses.append("s.department_id = %s")
        params.append(int(department_id))
    if subject_id.isdigit():
        clauses.append("sub.subject_id = %s")
        params.append(int(subject_id))

    having_sql = ""
    if shortage_only:
        having_sql = "HAVING COUNT(a.attendance_id) > 0 AND attendance_pct < %s"
        params.append(threshold)

    where_sql = " AND ".join(clauses)
    return fetch_all(
        f"""
        SELECT
            s.roll_number,
            s.full_name AS student_name,
            d.department_code,
            s.semester,
            s.section,
            sub.subject_code,
            sub.subject_name,
            COUNT(a.attendance_id) AS total_classes,
            SUM(CASE WHEN a.status = 'PRESENT' THEN 1 ELSE 0 END) AS present_count,
            SUM(CASE WHEN a.status = 'LATE' THEN 1 ELSE 0 END) AS late_count,
            SUM(CASE WHEN a.status = 'EXCUSED' THEN 1 ELSE 0 END) AS excused_count,
            SUM(CASE WHEN a.status = 'ABSENT' THEN 1 ELSE 0 END) AS absent_count,
            ROUND(
                COALESCE(
                    100.0 * SUM(CASE WHEN a.status IN ('PRESENT', 'LATE', 'EXCUSED') THEN 1 ELSE 0 END)
                    / NULLIF(COUNT(a.attendance_id), 0),
                    0.00
                ),
                2
            ) AS attendance_pct
        FROM enrollments e
        INNER JOIN students s ON e.student_id = s.student_id
        INNER JOIN departments d ON s.department_id = d.department_id
        INNER JOIN subjects sub ON e.subject_id = sub.subject_id
        LEFT JOIN attendance a
            ON a.student_id = e.student_id
            AND a.subject_id = e.subject_id
        WHERE {where_sql}
        GROUP BY
            s.student_id, s.roll_number, s.full_name, d.department_code,
            s.semester, s.section, sub.subject_id, sub.subject_code, sub.subject_name
        {having_sql}
        ORDER BY attendance_pct ASC, s.roll_number ASC, sub.subject_code ASC
        """,
        tuple(params),
    )


@reports_bp.route("/")
def index():
    """Render attendance percentage reports and shortage filters."""
    db_status = test_db_connection()
    threshold = current_app.config["ATTENDANCE_THRESHOLD"]
    department_id = request.args.get("department_id", "")
    subject_id = request.args.get("subject_id", "")
    shortage_only = request.args.get("shortage_only") == "1"

    if not (db_status["ok"] and db_status["schema_ready"]):
        return render_template(
            "reports.html",
            db_status=db_status,
            rows=[],
            departments=[],
            subjects=[],
            threshold=threshold,
            filters={"department_id": department_id, "subject_id": subject_id, "shortage_only": shortage_only},
        )

    rows = _query_report_rows(department_id, subject_id, shortage_only, threshold)
    departments = fetch_all(
        "SELECT department_id, department_code, department_name FROM departments ORDER BY department_code"
    )
    subjects = fetch_all(
        "SELECT subject_id, subject_code, subject_name FROM subjects ORDER BY subject_code"
    )
    return render_template(
        "reports.html",
        db_status=db_status,
        rows=rows,
        departments=departments,
        subjects=subjects,
        threshold=threshold,
        filters={"department_id": department_id, "subject_id": subject_id, "shortage_only": shortage_only},
    )


@reports_bp.route("/export")
def export_csv():
    """Export filtered attendance report as a CSV download."""
    db_status = test_db_connection()
    if not (db_status["ok"] and db_status["schema_ready"]):
        return Response("Database is not initialized.", status=503, mimetype="text/plain")

    threshold = current_app.config["ATTENDANCE_THRESHOLD"]
    department_id = request.args.get("department_id", "")
    subject_id = request.args.get("subject_id", "")
    shortage_only = request.args.get("shortage_only") == "1"
    rows = _query_report_rows(department_id, subject_id, shortage_only, threshold)

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Roll Number",
            "Student Name",
            "Department",
            "Semester",
            "Section",
            "Subject Code",
            "Subject Name",
            "Total Classes",
            "Present",
            "Late",
            "Excused",
            "Absent",
            "Attendance %",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                r["roll_number"],
                r["student_name"],
                r["department_code"],
                r["semester"],
                r["section"],
                r["subject_code"],
                r["subject_name"],
                r["total_classes"],
                r["present_count"],
                r["late_count"],
                r["excused_count"],
                r["absent_count"],
                r["attendance_pct"],
            ]
        )

    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=attendance_report.csv"},
    )
