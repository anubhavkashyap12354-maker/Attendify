-- ============================================================================
-- DBMS Demo 01: INNER JOIN, LEFT JOIN, and Subqueries
-- Run against attendance_planner after loading database/schema.sql
-- ============================================================================

USE attendance_planner;

-- 1. INNER JOIN: Student attendance ledger with subject, department, and faculty
SELECT
    s.roll_number,
    s.full_name AS student_name,
    d.department_code,
    sub.subject_code,
    sub.subject_name,
    f.full_name AS marked_by,
    a.attendance_date,
    a.session_slot,
    a.status
FROM attendance a
INNER JOIN students s ON a.student_id = s.student_id
INNER JOIN subjects sub ON a.subject_id = sub.subject_id
INNER JOIN departments d ON s.department_id = d.department_id
INNER JOIN faculty f ON a.marked_by_faculty_id = f.faculty_id
ORDER BY a.attendance_date DESC, sub.subject_code, s.roll_number;

-- 2. LEFT JOIN: Every enrolled (student, subject) pair, even if 0 classes held yet
SELECT
    s.roll_number,
    s.full_name AS student_name,
    sub.subject_code,
    sub.subject_name,
    COUNT(a.attendance_id) AS total_classes,
    SUM(CASE WHEN a.status IN ('PRESENT', 'LATE', 'EXCUSED') THEN 1 ELSE 0 END) AS attended_classes,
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
INNER JOIN subjects sub ON e.subject_id = sub.subject_id
LEFT JOIN attendance a
    ON a.student_id = e.student_id
    AND a.subject_id = e.subject_id
GROUP BY s.student_id, s.roll_number, s.full_name, sub.subject_id, sub.subject_code, sub.subject_name
ORDER BY attendance_pct ASC, s.roll_number;

-- 3a. Scalar Subquery: Students whose overall attendance % meets or exceeds the global average
SELECT
    s.roll_number,
    s.full_name,
    ROUND(
        100.0 * SUM(CASE WHEN a.status IN ('PRESENT', 'LATE', 'EXCUSED') THEN 1 ELSE 0 END)
        / NULLIF(COUNT(a.attendance_id), 0),
        2
    ) AS student_pct,
    (
        SELECT ROUND(
            100.0 * SUM(CASE WHEN status IN ('PRESENT', 'LATE', 'EXCUSED') THEN 1 ELSE 0 END)
            / NULLIF(COUNT(*), 0),
            2
        )
        FROM attendance
    ) AS global_avg_pct
FROM students s
INNER JOIN attendance a ON a.student_id = s.student_id
GROUP BY s.student_id, s.roll_number, s.full_name
HAVING student_pct >= global_avg_pct
ORDER BY student_pct DESC, s.roll_number;

-- 3b. Non-correlated Subquery (IN): Students enrolled in Database Management Systems (CS501)
SELECT
    roll_number,
    full_name,
    semester,
    section
FROM students
WHERE student_id IN (
    SELECT e.student_id
    FROM enrollments e
    INNER JOIN subjects sub ON e.subject_id = sub.subject_id
    WHERE sub.subject_code = 'CS501'
);

-- 4. Correlated Subquery: Students whose overall attendance % is below their department average
SELECT
    s.roll_number,
    s.full_name,
    d.department_code,
    ROUND(
        100.0 * SUM(CASE WHEN a.status IN ('PRESENT', 'LATE', 'EXCUSED') THEN 1 ELSE 0 END)
        / NULLIF(COUNT(a.attendance_id), 0),
        2
    ) AS student_pct
FROM students s
INNER JOIN departments d ON s.department_id = d.department_id
INNER JOIN attendance a ON a.student_id = s.student_id
GROUP BY s.student_id, s.roll_number, s.full_name, s.department_id, d.department_code
HAVING student_pct < (
    SELECT
        100.0 * SUM(CASE WHEN a2.status IN ('PRESENT', 'LATE', 'EXCUSED') THEN 1 ELSE 0 END)
        / NULLIF(COUNT(a2.attendance_id), 0)
    FROM students s2
    INNER JOIN attendance a2 ON a2.student_id = s2.student_id
    WHERE s2.department_id = s.department_id
);

-- 5. EXISTS Subquery: Faculty who have marked at least one ABSENT record
SELECT
    f.employee_code,
    f.full_name,
    f.designation
FROM faculty f
WHERE EXISTS (
    SELECT 1
    FROM attendance a
    WHERE a.marked_by_faculty_id = f.faculty_id
      AND a.status = 'ABSENT'
);
