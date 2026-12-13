"""Subject catalog, faculty mapping, and student enrollment routes."""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from mysql.connector import Error as MySQLError
from app.db import execute_tx, fetch_all, test_db_connection

subjects_bp = Blueprint("subjects", __name__)


@subjects_bp.route("/", methods=["GET", "POST"])
def index():
    """List subjects and create a new subject."""
    db_status = test_db_connection()
    if not (db_status["ok"] and db_status["schema_ready"]):
        return render_template(
            "subjects.html",
            db_status=db_status,
            subjects=[],
            departments=[],
            faculty_list=[],
            students_list=[],
        )

    if request.method == "POST":
        subject_code = request.form.get("subject_code", "").strip().upper()
        subject_name = request.form.get("subject_name", "").strip()
        department_id = request.form.get("department_id", type=int)
        semester = request.form.get("semester", type=int)
        credits = request.form.get("credits", type=int)
        faculty_id = request.form.get("faculty_id", type=int)

        if not all([subject_code, subject_name, department_id, semester, credits, faculty_id]):
            flash("All subject fields are required.", "error")
            return redirect(url_for("subjects.index"))

        try:
            execute_tx(
                lambda cur: cur.execute(
                    """
                    INSERT INTO subjects
                        (subject_code, subject_name, department_id, semester, credits, faculty_id)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (subject_code, subject_name, department_id, semester, credits, faculty_id),
                )
            )
            flash(f"Created subject {subject_code} — {subject_name}.", "success")
        except MySQLError as exc:
            flash(f"Could not create subject: {exc.msg}", "error")
        return redirect(url_for("subjects.index"))

    subjects = fetch_all(
        """
        SELECT
            sub.subject_id,
            sub.subject_code,
            sub.subject_name,
            d.department_code,
            sub.semester,
            sub.credits,
            f.full_name AS faculty_name,
            f.employee_code,
            COUNT(DISTINCT e.student_id) AS enrolled_students
        FROM subjects sub
        INNER JOIN departments d ON sub.department_id = d.department_id
        INNER JOIN faculty f ON sub.faculty_id = f.faculty_id
        LEFT JOIN enrollments e ON e.subject_id = sub.subject_id
        GROUP BY
            sub.subject_id, sub.subject_code, sub.subject_name, d.department_code,
            sub.semester, sub.credits, f.full_name, f.employee_code
        ORDER BY sub.subject_code ASC
        """
    )
    departments = fetch_all(
        "SELECT department_id, department_code, department_name FROM departments ORDER BY department_code"
    )
    faculty_list = fetch_all(
        """
        SELECT f.faculty_id, f.employee_code, f.full_name, d.department_code
        FROM faculty f
        INNER JOIN departments d ON f.department_id = d.department_id
        WHERE f.is_active = 1
        ORDER BY f.full_name
        """
    )
    students_list = fetch_all(
        "SELECT student_id, roll_number, full_name FROM students WHERE is_active = 1 ORDER BY roll_number"
    )
    return render_template(
        "subjects.html",
        db_status=db_status,
        subjects=subjects,
        departments=departments,
        faculty_list=faculty_list,
        students_list=students_list,
    )


@subjects_bp.route("/enroll", methods=["POST"])
def enroll():
    """Enroll an active student in a subject."""
    db_status = test_db_connection()
    if not (db_status["ok"] and db_status["schema_ready"]):
        flash("Database is not ready.", "error")
        return redirect(url_for("subjects.index"))

    student_id = request.form.get("student_id", type=int)
    subject_id = request.form.get("subject_id", type=int)
    academic_year = request.form.get("academic_year", "2026-2027").strip()

    if not (student_id and subject_id and academic_year):
        flash("Student, subject, and academic year are required.", "error")
        return redirect(url_for("subjects.index"))

    try:
        execute_tx(
            lambda cur: cur.execute(
                """
                INSERT INTO enrollments (student_id, subject_id, academic_year)
                VALUES (%s, %s, %s)
                """,
                (student_id, subject_id, academic_year),
            )
        )
        flash("Student enrolled in subject successfully.", "success")
    except MySQLError as exc:
        flash(f"Enrollment failed: {exc.msg}", "error")
    return redirect(url_for("subjects.index"))
