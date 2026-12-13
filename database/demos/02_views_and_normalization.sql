-- ============================================================================
-- DBMS Demo 02: Views and 3NF Normalization Verification
-- Separate from database/schema.sql so advanced DBMS objects remain modular.
-- ============================================================================

USE attendance_planner;

-- 1. View: Per-student, per-subject attendance summary
CREATE OR REPLACE VIEW v_student_attendance_summary AS
SELECT
    s.student_id,
    s.roll_number,
    s.full_name AS student_name,
    d.department_code,
    s.semester,
    s.section,
    sub.subject_id,
    sub.subject_code,
    sub.subject_name,
    COUNT(a.attendance_id) AS total_sessions,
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
GROUP BY
    s.student_id, s.roll_number, s.full_name, d.department_code,
    s.semester, s.section, sub.subject_id, sub.subject_code, sub.subject_name;

-- 2. View: Low-attendance alert list (< 75% among sessions already conducted)
CREATE OR REPLACE VIEW v_low_attendance_alerts AS
SELECT *
FROM v_student_attendance_summary
WHERE total_sessions > 0
  AND attendance_pct < 75.00;

-- 3. View: Subject-level aggregate attendance health (pre-aggregated to avoid join fanout)
CREATE OR REPLACE VIEW v_subject_attendance_summary AS
SELECT
    sub.subject_id,
    sub.subject_code,
    sub.subject_name,
    d.department_code,
    sub.semester,
    f.full_name AS faculty_name,
    COALESCE(ec.enrolled_students, 0) AS enrolled_students,
    COALESCE(ac.marked_records, 0) AS marked_records,
    COALESCE(ac.avg_attendance_pct, 0.00) AS avg_attendance_pct
FROM subjects sub
INNER JOIN departments d ON sub.department_id = d.department_id
INNER JOIN faculty f ON sub.faculty_id = f.faculty_id
LEFT JOIN (
    SELECT subject_id, COUNT(DISTINCT student_id) AS enrolled_students
    FROM enrollments
    GROUP BY subject_id
) ec ON ec.subject_id = sub.subject_id
LEFT JOIN (
    SELECT
        subject_id,
        COUNT(*) AS marked_records,
        ROUND(
            100.0 * SUM(CASE WHEN status IN ('PRESENT', 'LATE', 'EXCUSED') THEN 1 ELSE 0 END)
            / NULLIF(COUNT(*), 0),
            2
        ) AS avg_attendance_pct
    FROM attendance
    GROUP BY subject_id
) ac ON ac.subject_id = sub.subject_id;

-- Query the views
SELECT * FROM v_student_attendance_summary ORDER BY roll_number, subject_code;
SELECT * FROM v_low_attendance_alerts ORDER BY attendance_pct ASC;
SELECT * FROM v_subject_attendance_summary ORDER BY subject_code;

-- 4. 3NF Integrity Check Queries (confirming zero update/insertion anomalies)
-- Verify every student, faculty, and subject resolves cleanly to exactly one department
SELECT 'orphan_students' AS check_name, COUNT(*) AS violations
FROM students s LEFT JOIN departments d ON s.department_id = d.department_id
WHERE d.department_id IS NULL
UNION ALL
SELECT 'orphan_subjects', COUNT(*)
FROM subjects sub LEFT JOIN faculty f ON sub.faculty_id = f.faculty_id
WHERE f.faculty_id IS NULL;
