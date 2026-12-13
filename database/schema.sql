-- ============================================================================
-- Attendance Management System — Normalized 3NF MySQL 8.4 Schema & Seed Data
-- Non-destructive script: creates database and tables only if they do not exist.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS attendance_planner
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE attendance_planner;

-- ----------------------------------------------------------------------------
-- 1. Departments (3NF lookup prevents repeating department names across tables)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS departments (
    department_id INT AUTO_INCREMENT PRIMARY KEY,
    department_code VARCHAR(16) NOT NULL,
    department_name VARCHAR(100) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_departments_code UNIQUE (department_code),
    CONSTRAINT uq_departments_name UNIQUE (department_name)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 2. Faculty
-- ----------------------------------------------------------------------------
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
) ENGINE=InnoDB;

CREATE INDEX idx_faculty_department ON faculty (department_id);

-- ----------------------------------------------------------------------------
-- 3. Students
-- ----------------------------------------------------------------------------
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
) ENGINE=InnoDB;

CREATE INDEX idx_students_dept_sem_sec ON students (department_id, semester, section);
CREATE INDEX idx_students_name ON students (full_name);

-- ----------------------------------------------------------------------------
-- 4. Subjects
-- ----------------------------------------------------------------------------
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
) ENGINE=InnoDB;

CREATE INDEX idx_subjects_dept_sem ON subjects (department_id, semester);
CREATE INDEX idx_subjects_faculty ON subjects (faculty_id);

-- ----------------------------------------------------------------------------
-- 5. Enrollments (M:N bridge between Students and Subjects)
-- ----------------------------------------------------------------------------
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
) ENGINE=InnoDB;

CREATE INDEX idx_enrollments_subject ON enrollments (subject_id);

-- ----------------------------------------------------------------------------
-- 6. Attendance
-- ----------------------------------------------------------------------------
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
) ENGINE=InnoDB;

CREATE INDEX idx_attendance_subject_date ON attendance (subject_id, attendance_date);
CREATE INDEX idx_attendance_student_date ON attendance (student_id, attendance_date);
CREATE INDEX idx_attendance_status ON attendance (status);

-- ============================================================================
-- Sample Demonstration Data (Idempotent via INSERT IGNORE)
-- ============================================================================

INSERT IGNORE INTO departments (department_id, department_code, department_name) VALUES
    (1, 'CSE', 'Computer Science and Engineering'),
    (2, 'ECE', 'Electronics and Communication Engineering'),
    (3, 'IT',  'Information Technology');

INSERT IGNORE INTO faculty (faculty_id, employee_code, full_name, email, phone, designation, department_id) VALUES
    (1, 'FAC-101', 'Dr. Meera Kulkarni',  'meera.kulkarni@college.edu',  '9876543210', 'Professor',           1),
    (2, 'FAC-102', 'Prof. Arjun Nair',    'arjun.nair@college.edu',      '9876543211', 'Associate Professor', 1),
    (3, 'FAC-201', 'Dr. Priya Deshmukh',  'priya.deshmukh@college.edu',  '9876543212', 'Assistant Professor', 2),
    (4, 'FAC-301', 'Prof. Rohan Verma',   'rohan.verma@college.edu',     '9876543213', 'Assistant Professor', 3);

INSERT IGNORE INTO students (student_id, roll_number, full_name, email, department_id, semester, section, admission_year) VALUES
    (1, '24CSE001', 'Aarav Sharma',    'aarav.sharma@student.college.edu',    1, 5, 'A', 2024),
    (2, '24CSE002', 'Diya Patel',      'diya.patel@student.college.edu',      1, 5, 'A', 2024),
    (3, '24CSE003', 'Kabir Mehta',     'kabir.mehta@student.college.edu',     1, 5, 'A', 2024),
    (4, '24CSE004', 'Sneha Iyer',      'sneha.iyer@student.college.edu',      1, 5, 'B', 2024),
    (5, '24CSE005', 'Vikram Joshi',    'vikram.joshi@student.college.edu',    1, 5, 'B', 2024),
    (6, '24ECE001', 'Ananya Rao',      'ananya.rao@student.college.edu',      2, 5, 'A', 2024),
    (7, '24ECE002', 'Siddharth Menon', 'siddharth.menon@student.college.edu', 2, 5, 'A', 2024),
    (8, '24IT001',  'Neha Gupta',      'neha.gupta@student.college.edu',      3, 5, 'A', 2024);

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

-- Sample attendance across 5 lecture dates (includes <75% shortage cases for reports)
INSERT IGNORE INTO attendance (student_id, subject_id, marked_by_faculty_id, attendance_date, session_slot, status, remarks) VALUES
    -- CS501 (Database Management Systems)
    (1, 1, 1, '2026-12-01', 1, 'PRESENT', NULL),
    (1, 1, 1, '2026-12-03', 1, 'PRESENT', NULL),
    (1, 1, 1, '2026-12-05', 1, 'PRESENT', NULL),
    (1, 1, 1, '2026-12-08', 1, 'LATE',    'Arrived 5 mins late'),
    (1, 1, 1, '2026-12-10', 1, 'PRESENT', NULL),

    (2, 1, 1, '2026-12-01', 1, 'PRESENT', NULL),
    (2, 1, 1, '2026-12-03', 1, 'ABSENT',  NULL),
    (2, 1, 1, '2026-12-05', 1, 'ABSENT',  NULL),
    (2, 1, 1, '2026-12-08', 1, 'PRESENT', NULL),
    (2, 1, 1, '2026-12-10', 1, 'ABSENT',  'Medical leave'),

    (3, 1, 1, '2026-12-01', 1, 'PRESENT', NULL),
    (3, 1, 1, '2026-12-03', 1, 'PRESENT', NULL),
    (3, 1, 1, '2026-12-05', 1, 'EXCUSED', 'Hackathon representation'),
    (3, 1, 1, '2026-12-08', 1, 'PRESENT', NULL),
    (3, 1, 1, '2026-12-10', 1, 'PRESENT', NULL),

    (4, 1, 1, '2026-12-01', 1, 'ABSENT',  NULL),
    (4, 1, 1, '2026-12-03', 1, 'ABSENT',  NULL),
    (4, 1, 1, '2026-12-05', 1, 'PRESENT', NULL),
    (4, 1, 1, '2026-12-08', 1, 'ABSENT',  NULL),
    (4, 1, 1, '2026-12-10', 1, 'PRESENT', NULL),

    (5, 1, 1, '2026-12-01', 1, 'PRESENT', NULL),
    (5, 1, 1, '2026-12-03', 1, 'PRESENT', NULL),
    (5, 1, 1, '2026-12-05', 1, 'PRESENT', NULL),
    (5, 1, 1, '2026-12-08', 1, 'PRESENT', NULL),
    (5, 1, 1, '2026-12-10', 1, 'ABSENT',  NULL),

    -- CS502 (Operating Systems)
    (1, 2, 2, '2026-12-02', 2, 'PRESENT', NULL),
    (1, 2, 2, '2026-12-04', 2, 'PRESENT', NULL),
    (1, 2, 2, '2026-12-09', 2, 'ABSENT',  NULL),

    (2, 2, 2, '2026-12-02', 2, 'PRESENT', NULL),
    (2, 2, 2, '2026-12-04', 2, 'PRESENT', NULL),
    (2, 2, 2, '2026-12-09', 2, 'PRESENT', NULL),

    (3, 2, 2, '2026-12-02', 2, 'ABSENT',  NULL),
    (3, 2, 2, '2026-12-04', 2, 'ABSENT',  NULL),
    (3, 2, 2, '2026-12-09', 2, 'PRESENT', NULL),

    -- EC501 & IT501
    (6, 4, 3, '2026-12-02', 1, 'PRESENT', NULL),
    (6, 4, 3, '2026-12-04', 1, 'PRESENT', NULL),
    (7, 4, 3, '2026-12-02', 1, 'ABSENT',  NULL),
    (7, 4, 3, '2026-12-04', 1, 'PRESENT', NULL),
    (8, 5, 4, '2026-12-03', 3, 'PRESENT', NULL),
    (8, 5, 4, '2026-12-06', 3, 'PRESENT', NULL);
