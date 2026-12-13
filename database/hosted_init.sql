-- ============================================================================
-- Attendify / Attendance Planner 2.0 — Hosted MySQL Initialization Script
-- Safe for managed MySQL providers with a pre-assigned database name:
--   - Does NOT run CREATE DATABASE or USE statements.
--   - Creates the 6 normalized 3NF tables and 3 reporting views.
--   - Seeds 100% synthetic portfolio demonstration records only.
-- ============================================================================

-- 1. Departments
CREATE TABLE IF NOT EXISTS departments (
    department_id INT AUTO_INCREMENT PRIMARY KEY,
    department_code VARCHAR(16) NOT NULL,
    department_name VARCHAR(100) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_departments_code UNIQUE (department_code),
    CONSTRAINT uq_departments_name UNIQUE (department_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Faculty
CREATE TABLE IF NOT EXISTS faculty (
    faculty_id INT AUTO_INCREMENT PRIMARY KEY,
    employee_code VARCHAR(20) NOT NULL,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL,
    phone VARCHAR(20) NULL,
    designation VARCHAR(60) NOT NULL DEFAULT 'Assistant Professor',
    department_id INT NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_faculty_emp_code UNIQUE (employee_code),
    CONSTRAINT uq_faculty_email UNIQUE (email),
    CONSTRAINT chk_faculty_active CHECK (is_active IN (0, 1)),
    CONSTRAINT fk_faculty_department
        FOREIGN KEY (department_id) REFERENCES departments(department_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_faculty_department ON faculty (department_id);

-- 3. Students
CREATE TABLE IF NOT EXISTS students (
    student_id INT AUTO_INCREMENT PRIMARY KEY,
    roll_number VARCHAR(24) NOT NULL,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL,
    department_id INT NOT NULL,
    semester TINYINT UNSIGNED NOT NULL,
    section CHAR(1) NOT NULL DEFAULT 'A',
    admission_year YEAR NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_students_roll UNIQUE (roll_number),
    CONSTRAINT uq_students_email UNIQUE (email),
    CONSTRAINT chk_students_semester CHECK (semester BETWEEN 1 AND 8),
    CONSTRAINT chk_students_section CHECK (section IN ('A', 'B', 'C', 'D')),
    CONSTRAINT chk_students_admission_year CHECK (admission_year >= 2000),
    CONSTRAINT chk_students_active CHECK (is_active IN (0, 1)),
    CONSTRAINT fk_students_department
        FOREIGN KEY (department_id) REFERENCES departments(department_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_students_dept_sem_sec ON students (department_id, semester, section);
CREATE INDEX idx_students_name ON students (full_name);

-- 4. Subjects
CREATE TABLE IF NOT EXISTS subjects (
    subject_id INT AUTO_INCREMENT PRIMARY KEY,
    subject_code VARCHAR(20) NOT NULL,
    subject_name VARCHAR(140) NOT NULL,
    department_id INT NOT NULL,
    semester TINYINT UNSIGNED NOT NULL,
    credits TINYINT UNSIGNED NOT NULL,
    faculty_id INT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_subjects_code UNIQUE (subject_code),
    CONSTRAINT chk_subjects_semester CHECK (semester BETWEEN 1 AND 8),
    CONSTRAINT chk_subjects_credits CHECK (credits BETWEEN 1 AND 6),
    CONSTRAINT fk_subjects_department
        FOREIGN KEY (department_id) REFERENCES departments(department_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    CONSTRAINT fk_subjects_faculty
        FOREIGN KEY (faculty_id) REFERENCES faculty(faculty_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_subjects_dept_sem ON subjects (department_id, semester);
CREATE INDEX idx_subjects_faculty ON subjects (faculty_id);

-- 5. Enrollments
CREATE TABLE IF NOT EXISTS enrollments (
    enrollment_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    subject_id INT NOT NULL,
    academic_year VARCHAR(9) NOT NULL DEFAULT '2026-2027',
    enrolled_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_enrollment_student_subject_year
        UNIQUE (student_id, subject_id, academic_year),
    CONSTRAINT fk_enrollments_student
        FOREIGN KEY (student_id) REFERENCES students(student_id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    CONSTRAINT fk_enrollments_subject
        FOREIGN KEY (subject_id) REFERENCES subjects(subject_id)
        ON UPDATE CASCADE
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_enrollments_subject ON enrollments (subject_id);

-- 6. Attendance
CREATE TABLE IF NOT EXISTS attendance (
    attendance_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    subject_id INT NOT NULL,
    marked_by_faculty_id INT NOT NULL,
    attendance_date DATE NOT NULL,
    session_slot TINYINT UNSIGNED NOT NULL DEFAULT 1,
    status ENUM('PRESENT', 'ABSENT', 'LATE', 'EXCUSED') NOT NULL,
    remarks VARCHAR(255) NULL,
    marked_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_attendance_session
        UNIQUE (student_id, subject_id, attendance_date, session_slot),
    CONSTRAINT chk_attendance_slot CHECK (session_slot BETWEEN 1 AND 8),
    CONSTRAINT fk_attendance_student
        FOREIGN KEY (student_id) REFERENCES students(student_id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    CONSTRAINT fk_attendance_subject
        FOREIGN KEY (subject_id) REFERENCES subjects(subject_id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    CONSTRAINT fk_attendance_faculty
        FOREIGN KEY (marked_by_faculty_id) REFERENCES faculty(faculty_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_attendance_subject_date ON attendance (subject_id, attendance_date);
CREATE INDEX idx_attendance_student_date ON attendance (student_id, attendance_date);
CREATE INDEX idx_attendance_status ON attendance (status);

-- ============================================================================
-- Reporting Views (Preserved for DBMS Showcase & Analytics)
-- ============================================================================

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

CREATE OR REPLACE VIEW v_low_attendance_alerts AS
SELECT *
FROM v_student_attendance_summary
WHERE total_sessions > 0
  AND attendance_pct < 75.00;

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

-- ============================================================================
-- Synthetic Portfolio Demonstration Data (Zero Real PII)
-- ============================================================================

INSERT IGNORE INTO departments (department_id, department_code, department_name) VALUES
    (1, 'CSE', 'Computer Science and Engineering'),
    (2, 'ECE', 'Electronics and Communication Engineering'),
    (3, 'IT',  'Information Technology');

INSERT IGNORE INTO faculty (faculty_id, employee_code, full_name, email, phone, designation, department_id) VALUES
    (1, 'DEMO-F101', 'Dr. Elena Vance',    'faculty101@demo.example.edu', '555-0101', 'Professor',           1),
    (2, 'DEMO-F102', 'Prof. Marcus Reed',  'faculty102@demo.example.edu', '555-0102', 'Associate Professor', 1),
    (3, 'DEMO-F201', 'Dr. Nadia Lin',      'faculty201@demo.example.edu', '555-0103', 'Assistant Professor', 2),
    (4, 'DEMO-F301', 'Prof. Julian Cole',  'faculty301@demo.example.edu', '555-0104', 'Assistant Professor', 3);

INSERT IGNORE INTO students (student_id, roll_number, full_name, email, department_id, semester, section, admission_year) VALUES
    (1, '24CSE101', 'Demo Student 01', 'student101@demo.example.edu', 1, 5, 'A', 2024),
    (2, '24CSE102', 'Demo Student 02', 'student102@demo.example.edu', 1, 5, 'A', 2024),
    (3, '24CSE103', 'Demo Student 03', 'student103@demo.example.edu', 1, 5, 'A', 2024),
    (4, '24CSE104', 'Demo Student 04', 'student104@demo.example.edu', 1, 5, 'B', 2024),
    (5, '24CSE105', 'Demo Student 05', 'student105@demo.example.edu', 1, 5, 'B', 2024),
    (6, '24ECE101', 'Demo Student 06', 'student201@demo.example.edu', 2, 5, 'A', 2024),
    (7, '24ECE102', 'Demo Student 07', 'student202@demo.example.edu', 2, 5, 'A', 2024),
    (8, '24IT101',  'Demo Student 08', 'student301@demo.example.edu', 3, 5, 'A', 2024),
    (9, '24IT102',  'Demo Student 09', 'student302@demo.example.edu', 3, 3, 'A', 2025),
    (10,'24ECE103', 'Demo Student 10', 'student203@demo.example.edu', 2, 3, 'B', 2025);

INSERT IGNORE INTO subjects (subject_id, subject_code, subject_name, department_id, semester, credits, faculty_id) VALUES
    (1, 'CS501', 'Database Management Systems',      1, 5, 4, 1),
    (2, 'CS502', 'Operating Systems',                1, 5, 4, 2),
    (3, 'CS503', 'Computer Networks',                1, 5, 3, 1),
    (4, 'EC501', 'Digital Signal Processing',        2, 5, 4, 3),
    (5, 'IT501', 'Web Application Engineering',      3, 5, 3, 4);

INSERT IGNORE INTO enrollments (student_id, subject_id, academic_year) VALUES
    (1, 1, '2026-2027'), (1, 2, '2026-2027'), (1, 3, '2026-2027'),
    (2, 1, '2026-2027'), (2, 2, '2026-2027'), (2, 3, '2026-2027'),
    (3, 1, '2026-2027'), (3, 2, '2026-2027'), (3, 3, '2026-2027'),
    (4, 1, '2026-2027'), (4, 2, '2026-2027'),
    (5, 1, '2026-2027'), (5, 2, '2026-2027'),
    (6, 4, '2026-2027'), (7, 4, '2026-2027'),
    (8, 5, '2026-2027'), (8, 1, '2026-2027');

-- Multi-week synthetic attendance data (supports daily, weekly, and monthly charts)
INSERT IGNORE INTO attendance (student_id, subject_id, marked_by_faculty_id, attendance_date, session_slot, status, remarks) VALUES
    -- November 2026
    (1, 1, 1, '2026-11-18', 1, 'PRESENT', NULL),
    (2, 1, 1, '2026-11-18', 1, 'PRESENT', NULL),
    (3, 1, 1, '2026-11-18', 1, 'ABSENT',  NULL),
    (4, 1, 1, '2026-11-18', 1, 'ABSENT',  NULL),
    (5, 1, 1, '2026-11-18', 1, 'PRESENT', NULL),

    (1, 2, 2, '2026-11-24', 2, 'PRESENT', NULL),
    (2, 2, 2, '2026-11-24', 2, 'PRESENT', NULL),
    (3, 2, 2, '2026-11-24', 2, 'ABSENT',  NULL),
    (6, 4, 3, '2026-11-25', 1, 'PRESENT', NULL),
    (7, 4, 3, '2026-11-25', 1, 'LATE',    'Lab transit delay'),

    -- December 2026 Week 1 & Week 2
    (1, 1, 1, '2026-12-01', 1, 'PRESENT', NULL),
    (1, 1, 1, '2026-12-03', 1, 'PRESENT', NULL),
    (1, 1, 1, '2026-12-08', 1, 'LATE',    'Arrived 5 mins late'),
    (1, 1, 1, '2026-12-10', 1, 'PRESENT', NULL),

    (2, 1, 1, '2026-12-01', 1, 'PRESENT', NULL),
    (2, 1, 1, '2026-12-03', 1, 'ABSENT',  NULL),
    (2, 1, 1, '2026-12-08', 1, 'PRESENT', NULL),
    (2, 1, 1, '2026-12-10', 1, 'ABSENT',  'Medical leave'),

    (3, 1, 1, '2026-12-01', 1, 'PRESENT', NULL),
    (3, 1, 1, '2026-12-03', 1, 'EXCUSED', 'Symposium duty'),
    (3, 1, 1, '2026-12-08', 1, 'PRESENT', NULL),
    (3, 1, 1, '2026-12-10', 1, 'PRESENT', NULL),

    (4, 1, 1, '2026-12-01', 1, 'ABSENT',  NULL),
    (4, 1, 1, '2026-12-03', 1, 'ABSENT',  NULL),
    (4, 1, 1, '2026-12-08', 1, 'PRESENT', NULL),
    (4, 1, 1, '2026-12-10', 1, 'ABSENT',  NULL),

    (5, 1, 1, '2026-12-01', 1, 'PRESENT', NULL),
    (5, 1, 1, '2026-12-03', 1, 'PRESENT', NULL),
    (5, 1, 1, '2026-12-08', 1, 'PRESENT', NULL),
    (5, 1, 1, '2026-12-10', 1, 'ABSENT',  NULL),

    (1, 2, 2, '2026-12-02', 2, 'PRESENT', NULL),
    (1, 2, 2, '2026-12-09', 2, 'ABSENT',  NULL),
    (2, 2, 2, '2026-12-02', 2, 'PRESENT', NULL),
    (2, 2, 2, '2026-12-09', 2, 'PRESENT', NULL),
    (3, 2, 2, '2026-12-02', 2, 'ABSENT',  NULL),
    (3, 2, 2, '2026-12-09', 2, 'PRESENT', NULL),

    (6, 4, 3, '2026-12-04', 1, 'PRESENT', NULL),
    (7, 4, 3, '2026-12-04', 1, 'ABSENT',  NULL),
    (8, 5, 4, '2026-12-04', 3, 'PRESENT', NULL),
    (8, 5, 4, '2026-12-11', 3, 'PRESENT', NULL);
