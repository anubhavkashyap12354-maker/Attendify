"""Student directory and management routes."""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from mysql.connector import Error as MySQLError
from app.db import execute_tx, fetch_all, test_db_connection

students_bp = Blueprint("students", __name__)


@students_bp.route("/", methods=["GET", "POST"])
def index():
    """List students with filtering and handle adding a new student."""
    db_status = test_db_connection()
    if not (db_status["ok"] and db_status["schema_ready"]):
        return render_template(
            "students.html",
            db_status=db_status,
            students=[],
            departments=[],
            filters={"q": "", "department_id": "", "semester": ""},
        )

    if request.method == "POST":
        roll_number = request.form.get("roll_number", "").strip().upper()
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        department_id = request.form.get("department_id", type=int)
        semester = request.form.get("semester", type=int)
        section = request.form.get("section", "A").strip().upper()
        admission_year = request.form.get("admission_year", type=int)

        if not all([roll_number, full_name, email, department_id, semester, section, admission_year]):
            flash("All student fields are required.", "error")
            return redirect(url_for("students.index"))

        try:
            execute_tx(
                lambda cur: cur.execute(
                    """
                    INSERT INTO students
                        (roll_number, full_name, email, department_id, semester, section, admission_year)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (roll_number, full_name, email, department_id, semester, section, admission_year),
                )
            )
            flash(f"Added student {roll_number} — {full_name}.", "success")
        except MySQLError as exc:
            flash(f"Could not add student: {exc.msg}", "error")
        return redirect(url_for("students.index"))

    q = request.form.get("q", request.args.get("q", "")).strip()
    dept_filter = request.args.get("department_id", "")
    sem_filter = request.args.get("semester", "")

    clauses = ["1=1"]
    params: list[object] = []
    if q:
        clauses.append("(s.roll_number LIKE %s OR s.full_name LIKE %s OR s.email LIKE %s)")
        like = f"%{q}%"
        params.extend([like, like, like])
    if dept_filter.isdigit():
        clauses.append("s.department_id = %s")
        params.append(int(dept_filter))
    if sem_filter.isdigit():
        clauses.append("s.semester = %s")
        params.append(int(sem_filter))

    where_sql = " AND ".join(clauses)
    students = fetch_all(
        f"""
        SELECT
            s.student_id,
            s.roll_number,
            s.full_name,
            s.email,
            d.department_code,
            s.semester,
            s.section,
            s.admission_year,
            s.is_active,
            COUNT(DISTINCT e.subject_id) AS enrolled_subjects
        FROM students s
        INNER JOIN departments d ON s.department_id = d.department_id
        LEFT JOIN enrollments e ON e.student_id = s.student_id
        WHERE {where_sql}
        GROUP BY
            s.student_id, s.roll_number, s.full_name, s.email,
            d.department_code, s.semester, s.section, s.admission_year, s.is_active
        ORDER BY s.roll_number ASC
        """,
        tuple(params),
    )
    departments = fetch_all(
        "SELECT department_id, department_code, department_name FROM departments ORDER BY department_code"
    )
    return render_template(
        "students.html",
        db_status=db_status,
        students=students,
        departments=departments,
        filters={"q": q, "department_id": dept_filter, "semester": sem_filter},
    )


@students_bp.route("/<int:student_id>/toggle", methods=["POST"])
def toggle_active(student_id: int):
    """Toggle a student's active status."""
    db_status = test_db_connection()
    if not (db_status["ok"] and db_status["schema_ready"]):
        flash("Database is not ready.", "error")
        return redirect(url_for("students.index"))

    try:
        updated = execute_tx(
            lambda cur: (
                cur.execute(
                    "UPDATE students SET is_active = 1 - is_active WHERE student_id = %s",
                    (student_id,),
                ),
                cur.rowcount,
            )[1]
        )
        if updated:
            flash("Updated student status.", "success")
        else:
            flash("Student not found.", "error")
    except MySQLError as exc:
        flash(f"Failed to update student: {exc.msg}", "error")
    return redirect(url_for("students.index"))
