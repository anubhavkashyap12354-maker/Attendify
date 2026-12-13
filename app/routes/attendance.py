"""Transactional attendance marking routes."""

from datetime import date
from flask import Blueprint, flash, redirect, render_template, request, url_for
from mysql.connector import Error as MySQLError
from app.db import execute_tx, fetch_all, fetch_one, test_db_connection

attendance_bp = Blueprint("attendance", __name__)

VALID_STATUSES = ("PRESENT", "ABSENT", "LATE", "EXCUSED")


def _parse_iso_date(raw_value: str | None, fallback: str) -> tuple[str, bool]:
    """Validate YYYY-MM-DD date input, returning (valid_date, was_valid)."""
    cleaned = (raw_value or "").strip()
    if not cleaned:
        return fallback, False
    try:
        return date.fromisoformat(cleaned).isoformat(), True
    except ValueError:
        return fallback, False


@attendance_bp.route("/", methods=["GET", "POST"])
def mark():
    """Load enrolled students for a subject/date/slot and save attendance atomically."""
    db_status = test_db_connection()
    today_iso = date.today().isoformat()

    if not (db_status["ok"] and db_status["schema_ready"]):
        return render_template(
            "attendance.html",
            db_status=db_status,
            subjects=[],
            selected_subject=None,
            attendance_date=today_iso,
            session_slot=1,
            roster=[],
            statuses=VALID_STATUSES,
        )

    subjects = fetch_all(
        """
        SELECT sub.subject_id, sub.subject_code, sub.subject_name, sub.faculty_id, f.full_name AS faculty_name
        FROM subjects sub
        INNER JOIN faculty f ON sub.faculty_id = f.faculty_id
        ORDER BY sub.subject_code
        """
    )

    if request.method == "POST":
        subject_id = request.form.get("subject_id", type=int)
        attendance_date, date_ok = _parse_iso_date(request.form.get("attendance_date"), today_iso)
        session_slot = request.form.get("session_slot", default=1, type=int)

        subject = fetch_one(
            "SELECT subject_id, faculty_id, subject_code FROM subjects WHERE subject_id = %s",
            (subject_id,),
        )
        if not subject or not date_ok or session_slot is None or not (1 <= session_slot <= 8):
            flash("Invalid subject, attendance date, or session slot.", "error")
            return redirect(url_for("attendance.mark"))

        student_ids = sorted({int(sid) for sid in request.form.getlist("student_id") if sid.isdigit()})
        if not student_ids:
            flash("No enrolled students selected to mark.", "error")
            return redirect(
                url_for(
                    "attendance.mark",
                    subject_id=subject_id,
                    attendance_date=attendance_date,
                    session_slot=session_slot,
                )
            )

        enrolled_rows = fetch_all(
            """
            SELECT e.student_id
            FROM enrollments e
            INNER JOIN students s ON e.student_id = s.student_id
            WHERE e.subject_id = %s AND s.is_active = 1
            """,
            (subject_id,),
        )
        enrolled_ids = {row["student_id"] for row in enrolled_rows}
        if any(sid not in enrolled_ids for sid in student_ids):
            flash("One or more selected students are not actively enrolled in this subject.", "error")
            return redirect(
                url_for(
                    "attendance.mark",
                    subject_id=subject_id,
                    attendance_date=attendance_date,
                    session_slot=session_slot,
                )
            )

        rows = []
        for sid in student_ids:
            status = request.form.get(f"status_{sid}", "PRESENT").strip().upper()
            if status not in VALID_STATUSES:
                flash(f"Invalid attendance status '{status}'.", "error")
                return redirect(
                    url_for(
                        "attendance.mark",
                        subject_id=subject_id,
                        attendance_date=attendance_date,
                        session_slot=session_slot,
                    )
                )
            remarks = request.form.get(f"remarks_{sid}", "").strip() or None
            rows.append(
                (sid, subject_id, subject["faculty_id"], attendance_date, session_slot, status, remarks)
            )

        def _save_batch(cursor):
            cursor.executemany(
                """
                INSERT INTO attendance
                    (student_id, subject_id, marked_by_faculty_id, attendance_date, session_slot, status, remarks)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    marked_by_faculty_id = VALUES(marked_by_faculty_id),
                    status = VALUES(status),
                    remarks = VALUES(remarks)
                """,
                rows,
            )

        try:
            execute_tx(_save_batch)
            flash(
                f"Saved attendance for {len(rows)} students in {subject['subject_code']} "
                f"({attendance_date}, Slot {session_slot}).",
                "success",
            )
        except MySQLError as exc:
            flash(f"Transaction rolled back: {exc.msg}", "error")

        return redirect(
            url_for(
                "attendance.mark",
                subject_id=subject_id,
                attendance_date=attendance_date,
                session_slot=session_slot,
            )
        )

    selected_subject_id = request.args.get("subject_id", type=int)
    if not selected_subject_id and subjects:
        selected_subject_id = subjects[0]["subject_id"]

    raw_date = request.args.get("attendance_date")
    if raw_date is None:
        attendance_date = today_iso
    else:
        attendance_date, date_ok = _parse_iso_date(raw_date, today_iso)
        if not date_ok:
            flash("Invalid date filter provided; showing today's date instead.", "error")

    session_slot = request.args.get("session_slot", default=1, type=int)
    if session_slot is None or not (1 <= session_slot <= 8):
        flash("Session slot must be between 1 and 8; defaulted to Slot 1.", "error")
        session_slot = 1

    selected_subject = next((s for s in subjects if s["subject_id"] == selected_subject_id), None)
    roster = []
    if selected_subject:
        roster = fetch_all(
            """
            SELECT
                s.student_id,
                s.roll_number,
                s.full_name,
                d.department_code,
                s.semester,
                s.section,
                COALESCE(a.status, 'PRESENT') AS current_status,
                COALESCE(a.remarks, '') AS current_remarks,
                CASE WHEN a.attendance_id IS NOT NULL THEN 1 ELSE 0 END AS already_marked
            FROM enrollments e
            INNER JOIN students s ON e.student_id = s.student_id
            INNER JOIN departments d ON s.department_id = d.department_id
            LEFT JOIN attendance a
                ON a.student_id = s.student_id
                AND a.subject_id = e.subject_id
                AND a.attendance_date = %s
                AND a.session_slot = %s
            WHERE e.subject_id = %s
              AND s.is_active = 1
            ORDER BY s.roll_number ASC
            """,
            (attendance_date, session_slot, selected_subject_id),
        )

    return render_template(
        "attendance.html",
        db_status=db_status,
        subjects=subjects,
        selected_subject=selected_subject,
        attendance_date=attendance_date,
        session_slot=session_slot,
        roster=roster,
        statuses=VALID_STATUSES,
    )
