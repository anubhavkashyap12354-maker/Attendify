"""Real MySQL aggregation queries for Attendance Planner analytics and charts."""

from typing import Any
from app.db import fetch_all, fetch_one

VALID_GRANULARITIES = ("daily", "weekly", "monthly")
STATUS_ORDER = ("PRESENT", "ABSENT", "LATE", "EXCUSED")


def get_kpi_metrics(threshold: float) -> dict[str, Any]:
    """Compute top-level dashboard KPI metrics directly from MySQL."""
    metrics: dict[str, Any] = {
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

    counts = fetch_one(
        """
        SELECT
            (SELECT COUNT(*) FROM students WHERE is_active = 1) AS total_students,
            (SELECT COUNT(*) FROM students) AS registered_students,
            (SELECT COUNT(*) FROM subjects) AS total_subjects,
            (SELECT COUNT(*) FROM faculty WHERE is_active = 1) AS total_faculty,
            (SELECT COUNT(*) FROM attendance) AS total_sessions,
            ROUND(
                COALESCE(
                    (
                        SELECT 100.0 * SUM(CASE WHEN status IN ('PRESENT', 'LATE', 'EXCUSED') THEN 1 ELSE 0 END)
                            / NULLIF(COUNT(*), 0)
                        FROM attendance
                    ),
                    0.0
                ),
                1
            ) AS overall_pct
        """
    )
    if counts:
        metrics["total_students"] = int(counts["total_students"] or 0)
        metrics["registered_students"] = int(counts["registered_students"] or 0)
        metrics["total_subjects"] = int(counts["total_subjects"] or 0)
        metrics["total_faculty"] = int(counts["total_faculty"] or 0)
        metrics["total_sessions"] = int(counts["total_sessions"] or 0)
        metrics["overall_pct"] = float(counts["overall_pct"] or 0.0)

    shortage = fetch_one(
        """
        SELECT
            COUNT(*) AS pair_count,
            COUNT(DISTINCT student_id) AS student_count
        FROM (
            SELECT
                a.student_id,
                a.subject_id,
                100.0 * SUM(CASE WHEN a.status IN ('PRESENT', 'LATE', 'EXCUSED') THEN 1 ELSE 0 END)
                    / NULLIF(COUNT(a.attendance_id), 0) AS pct
            FROM attendance a
            INNER JOIN students s ON a.student_id = s.student_id
            WHERE s.is_active = 1
            GROUP BY a.student_id, a.subject_id
            HAVING COUNT(a.attendance_id) > 0 AND pct < %s
        ) low_pairs
        """,
        (threshold,),
    )
    if shortage:
        metrics["low_attendance_count"] = int(shortage["pair_count"] or 0)
        metrics["students_below_threshold"] = int(shortage["student_count"] or 0)

    # Genuine historical comparison across the two most recent recorded dates
    recent_dates = fetch_all(
        """
        SELECT
            DATE_FORMAT(attendance_date, '%Y-%m-%d') AS att_date,
            ROUND(
                100.0 * SUM(CASE WHEN status IN ('PRESENT', 'LATE', 'EXCUSED') THEN 1 ELSE 0 END)
                / NULLIF(COUNT(*), 0),
                1
            ) AS pct
        FROM attendance
        GROUP BY attendance_date
        ORDER BY attendance_date DESC
        LIMIT 2
        """
    )
    if len(recent_dates) == 2:
        latest_pct = float(recent_dates[0]["pct"] or 0.0)
        prev_pct = float(recent_dates[1]["pct"] or 0.0)
        metrics["trend_delta_pct"] = round(latest_pct - prev_pct, 1)
        metrics["trend_note"] = f"{recent_dates[0]['att_date']} vs {recent_dates[1]['att_date']}"

    return metrics


def get_attendance_trend(granularity: str = "daily") -> dict[str, Any]:
    """Return present and absent time-series counts grouped by day, week, or month."""
    mode = granularity if granularity in VALID_GRANULARITIES else "daily"

    if mode == "weekly":
        group_expr = "YEARWEEK(attendance_date, 3)"
        label_expr = "CONCAT(DATE_FORMAT(MIN(attendance_date), '%b %d'), ' (W', LPAD(WEEK(MIN(attendance_date), 3), 2, '0'), ')')"
    elif mode == "monthly":
        group_expr = "DATE_FORMAT(attendance_date, '%Y-%m')"
        label_expr = "DATE_FORMAT(MIN(attendance_date), '%b %Y')"
    else:
        group_expr = "attendance_date"
        label_expr = "DATE_FORMAT(attendance_date, '%b %d, %Y')"

    rows = fetch_all(
        f"""
        SELECT
            {group_expr} AS sort_key,
            {label_expr} AS bucket_label,
            SUM(CASE WHEN status = 'PRESENT' THEN 1 ELSE 0 END) AS present_count,
            SUM(CASE WHEN status = 'ABSENT' THEN 1 ELSE 0 END) AS absent_count,
            SUM(CASE WHEN status IN ('LATE', 'EXCUSED') THEN 1 ELSE 0 END) AS other_attended,
            COUNT(*) AS total_count,
            ROUND(
                COALESCE(
                    100.0 * SUM(CASE WHEN status IN ('PRESENT', 'LATE', 'EXCUSED') THEN 1 ELSE 0 END)
                    / NULLIF(COUNT(*), 0),
                    0.0
                ),
                1
            ) AS attendance_pct
        FROM attendance
        GROUP BY {group_expr}
        ORDER BY sort_key ASC
        """
    )

    return {
        "granularity": mode,
        "labels": [r["bucket_label"] for r in rows],
        "present": [int(r["present_count"] or 0) for r in rows],
        "absent": [int(r["absent_count"] or 0) for r in rows],
        "other_attended": [int(r["other_attended"] or 0) for r in rows],
        "totals": [int(r["total_count"] or 0) for r in rows],
        "percentages": [float(r["attendance_pct"] or 0.0) for r in rows],
    }


def get_department_comparison(semester: int | None = None) -> dict[str, Any]:
    """Return department-level attendance percentages without join fanout."""
    student_where = "WHERE is_active = 1"
    att_join_filter = "WHERE s.is_active = 1"
    student_params: list[Any] = []
    att_params: list[Any] = []

    if semester is not None:
        student_where += " AND semester = %s"
        att_join_filter += " AND s.semester = %s"
        student_params.append(semester)
        att_params.append(semester)

    rows = fetch_all(
        f"""
        SELECT
            d.department_id,
            d.department_code,
            d.department_name,
            COALESCE(sc.student_count, 0) AS student_count,
            COALESCE(ac.marked_records, 0) AS marked_records,
            COALESCE(ac.attendance_pct, 0.0) AS attendance_pct
        FROM departments d
        LEFT JOIN (
            SELECT department_id, COUNT(*) AS student_count
            FROM students
            {student_where}
            GROUP BY department_id
        ) sc ON sc.department_id = d.department_id
        LEFT JOIN (
            SELECT
                s.department_id,
                COUNT(a.attendance_id) AS marked_records,
                ROUND(
                    COALESCE(
                        100.0 * SUM(CASE WHEN a.status IN ('PRESENT', 'LATE', 'EXCUSED') THEN 1 ELSE 0 END)
                        / NULLIF(COUNT(a.attendance_id), 0),
                        0.0
                    ),
                    1
                ) AS attendance_pct
            FROM attendance a
            INNER JOIN students s ON a.student_id = s.student_id
            {att_join_filter}
            GROUP BY s.department_id
        ) ac ON ac.department_id = d.department_id
        ORDER BY d.department_code ASC
        """,
        tuple(student_params + att_params),
    )

    semesters = [
        int(r["semester"])
        for r in fetch_all("SELECT DISTINCT semester FROM students ORDER BY semester ASC")
    ]

    return {
        "semester": semester,
        "available_semesters": semesters,
        "departments": [
            {
                "department_id": int(r["department_id"]),
                "department_code": r["department_code"],
                "department_name": r["department_name"],
                "student_count": int(r["student_count"] or 0),
                "marked_records": int(r["marked_records"] or 0),
                "attendance_pct": float(r["attendance_pct"] or 0.0),
            }
            for r in rows
        ],
    }


def get_status_distribution() -> dict[str, Any]:
    """Return attendance status distribution counts and percentages."""
    rows = fetch_all("SELECT status, COUNT(*) AS cnt FROM attendance GROUP BY status")
    counts_by_status = {r["status"]: int(r["cnt"] or 0) for r in rows}
    total = sum(counts_by_status.values())

    counts = [counts_by_status.get(st, 0) for st in STATUS_ORDER]
    percentages = [
        round((100.0 * c / total), 1) if total > 0 else 0.0
        for c in counts
    ]

    return {
        "labels": ["Present", "Absent", "Late", "Excused"],
        "statuses": list(STATUS_ORDER),
        "counts": counts,
        "percentages": percentages,
        "total_records": total,
    }


def get_subject_performance(threshold: float, subject_id: int | None = None) -> dict[str, Any]:
    """Return subject-wise attendance comparison using separate pre-aggregated subqueries."""
    where_sql = ""
    params: list[Any] = []
    if subject_id is not None:
        where_sql = "WHERE sub.subject_id = %s"
        params.append(subject_id)

    rows = fetch_all(
        f"""
        SELECT
            sub.subject_id,
            sub.subject_code,
            sub.subject_name,
            d.department_code,
            sub.semester,
            f.full_name AS faculty_name,
            COALESCE(ec.enrolled_count, 0) AS enrolled_count,
            COALESCE(ac.marked_count, 0) AS marked_count,
            COALESCE(ac.avg_pct, 0.0) AS avg_pct
        FROM subjects sub
        INNER JOIN departments d ON sub.department_id = d.department_id
        INNER JOIN faculty f ON sub.faculty_id = f.faculty_id
        LEFT JOIN (
            SELECT subject_id, COUNT(DISTINCT student_id) AS enrolled_count
            FROM enrollments
            GROUP BY subject_id
        ) ec ON ec.subject_id = sub.subject_id
        LEFT JOIN (
            SELECT
                subject_id,
                COUNT(*) AS marked_count,
                ROUND(
                    100.0 * SUM(CASE WHEN status IN ('PRESENT', 'LATE', 'EXCUSED') THEN 1 ELSE 0 END)
                    / NULLIF(COUNT(*), 0),
                    2
                ) AS avg_pct
            FROM attendance
            GROUP BY subject_id
        ) ac ON ac.subject_id = sub.subject_id
        {where_sql}
        ORDER BY sub.subject_code ASC
        """,
        tuple(params),
    )

    subjects = []
    for r in rows:
        marked = int(r["marked_count"] or 0)
        avg = float(r["avg_pct"] or 0.0)
        subjects.append(
            {
                "subject_id": int(r["subject_id"]),
                "subject_code": r["subject_code"],
                "subject_name": r["subject_name"],
                "department_code": r["department_code"],
                "semester": int(r["semester"]),
                "faculty_name": r["faculty_name"],
                "enrolled_count": int(r["enrolled_count"] or 0),
                "marked_count": marked,
                "avg_pct": avg,
                "below_threshold": marked > 0 and avg < threshold,
            }
        )

    return {"threshold": threshold, "subject_id": subject_id, "subjects": subjects}
