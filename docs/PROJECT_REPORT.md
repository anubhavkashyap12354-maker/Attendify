# Attendance Management System — DBMS Project Report

**Technology Stack:** MySQL 8.4.9 (InnoDB) · Python 3.11.9 (Flask 3.1.3) · HTML5 · CSS3 · Vanilla JavaScript · Chart.js 4.4.7

---

## 1. Abstract

The **Attendance Management System (Attendance Planner 2.0)** is a relational database-driven web application designed to digitize, validate, and analyze student attendance in an academic institution. Built on a normalized **Third Normal Form (3NF / BCNF)** MySQL 8.4.9 InnoDB schema and a modular Flask backend (`mysql-connector-python`), the system replaces manual attendance registers with transactional, constraint-enforced session recording, automated attendance percentage calculation, 75% shortage alerting, interactive analytics charts, and CSV reporting through a dark Graphite Ember glassmorphism dashboard.

---

## 2. Problem Statement

Paper-based attendance registers and disconnected spreadsheets create several operational and data-integrity problems in colleges:
- Duplicate or conflicting attendance entries for the same lecture session.
- Redundant student, faculty, and department records causing update anomalies.
- Manual calculation errors when computing subject-wise attendance percentages and identifying students below the mandatory 75% threshold.
- Lack of transactional guarantees and concurrency control when multiple faculty members update records simultaneously.

---

## 3. Objectives

1. Design and implement a normalized **3NF/BCNF** relational database schema in MySQL 8.4.9 with `PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, `NOT NULL`, and `CHECK` constraints.
2. Build a clean Flask web application with an application factory, environment-based configuration, MySQL health diagnostics, and JSON analytics endpoints.
3. Provide a modern college management dashboard featuring 4 interactive database-backed charts, student management, subject & enrollment management, transactional attendance marking, and attendance reports with CSV export.
4. Demonstrate five core B.Tech DBMS syllabus concepts: database application integration, advanced `JOIN`s/subqueries/views, 1NF–3NF/BCNF normalization, ACID transactions, and InnoDB row-level concurrency control.

---

## 4. Existing System and Proposed System

| Aspect | Existing Manual / Spreadsheet System | Proposed Attendance Management System |
|---|---|---|
| **Data Storage** | Paper registers or unlinked spreadsheets | Normalized 6-table MySQL 8.4.9 InnoDB database |
| **Integrity Checks** | Manual review; invalid slots or duplicate entries possible | Enforced `UNIQUE`, `CHECK`, `NOT NULL`, and 9 `FOREIGN KEY` constraints |
| **Attendance Calculation** | Manual tallying per student per subject | Real-time SQL aggregation & reusable views (`v_student_attendance_summary`) |
| **Analytics & Alerts** | End-of-semester manual filtering | 4 interactive Chart.js charts + automatic `< 75%` flagging |
| **Multi-User Safety** | File locks or overwritten sheets | ACID transactions (`execute_tx`) and InnoDB MVCC / row-level locking |
| **Export & Reporting** | Manual re-typing | One-click filtered CSV export (`/reports/export`) |

---

## 5. Technology Stack

| Layer | Technology / Version | Purpose |
|---|---|---|
| **Database Server** | MySQL Community Server `8.4.9` (InnoDB) | Relational storage, constraints, views, ACID transactions, row locks |
| **Database GUI** | MySQL Workbench `8.0 CE` (`26.10.0.1`) | Schema execution, SQL verification, concurrent session demos |
| **Backend Runtime** | Python `3.11.9` inside `.venv` | Application logic and database orchestration |
| **Web Framework** | `Flask==3.1.3` | Application factory, Jinja2 templating, Blueprints, error handlers |
| **DB Driver** | `mysql-connector-python==26.10.0` | Parameterized SQL execution and explicit transaction control |
| **Config Management** | `python-dotenv==1.2.4` | Secure `.env` loading without hardcoding credentials |
| **Frontend & Charts** | HTML5, CSS3, Vanilla JS, `Chart.js 4.4.7` (local UMD) | Graphite Ember glassmorphic UI, 4 interactive charts, bulk marking, `/health/db` probe |

---

## 6. System Architecture

```mermaid
flowchart TD
    UI["Browser UI (Graphite Ember HTML5 / CSS3 / JS + Chart.js 4.4.7)"] -->|"HTML Routes & /api/analytics/*"| Flask["Flask App Factory (app/__init__.py)"]
    Flask --> BP["Blueprints: main, students, subjects, attendance, reports"]
    BP -->|"Queries & Transactions"| Analytics["Analytics & DB Layer (app/analytics.py + app/db.py)"]
    Analytics -->|"TCP localhost:3306 (mysql-connector-python)"| MySQL["MySQL 8.4.9 Server (MySQL84 / InnoDB)"]
    MySQL --> Schema["attendance_planner: 6 Base Tables + 3 Views"]
```

---

## 7. ER Diagram

```mermaid
erDiagram
    DEPARTMENTS ||--o{ FACULTY : employs
    DEPARTMENTS ||--o{ STUDENTS : enrolls_in_dept
    DEPARTMENTS ||--o{ SUBJECTS : offers
    FACULTY ||--o{ SUBJECTS : teaches
    STUDENTS ||--o{ ENROLLMENTS : registers
    SUBJECTS ||--o{ ENROLLMENTS : includes
    STUDENTS ||--o{ ATTENDANCE : receives
    SUBJECTS ||--o{ ATTENDANCE : tracks
    FACULTY ||--o{ ATTENDANCE : marks

    DEPARTMENTS {
        int department_id PK
        varchar department_code UK
        varchar department_name UK
        timestamp created_at
    }
    FACULTY {
        int faculty_id PK
        varchar employee_code UK
        varchar full_name
        varchar email UK
        varchar phone
        varchar designation
        int department_id FK
        tinyint is_active
        timestamp created_at
    }
    STUDENTS {
        int student_id PK
        varchar roll_number UK
        varchar full_name
        varchar email UK
        int department_id FK
        tinyint semester
        char section
        year admission_year
        tinyint is_active
        timestamp created_at
    }
    SUBJECTS {
        int subject_id PK
        varchar subject_code UK
        varchar subject_name
        int department_id FK
        tinyint semester
        tinyint credits
        int faculty_id FK
        timestamp created_at
    }
    ENROLLMENTS {
        int enrollment_id PK
        int student_id FK
        int subject_id FK
        varchar academic_year
        timestamp enrolled_at
    }
    ATTENDANCE {
        bigint attendance_id PK
        int student_id FK
        int subject_id FK
        int marked_by_faculty_id FK
        date attendance_date
        tinyint session_slot
        enum status
        varchar remarks
        timestamp marked_at
    }
```

---

## 8. Database Schema

Implemented in [database/schema.sql](file:///c:/Anubhav/Attendance%20Planner/database/schema.sql) under `attendance_planner` (all 6 tables use `ENGINE=InnoDB` and `utf8mb4_unicode_ci`):

1. **`departments`** — `department_id` (PK), `department_code` (UNIQUE), `department_name` (UNIQUE).
2. **`faculty`** — `faculty_id` (PK), `employee_code` (UNIQUE), `full_name`, `email` (UNIQUE), `phone`, `designation`, `department_id` (FK → `departments`), `is_active` (`CHECK (is_active IN (0, 1))`).
3. **`students`** — `student_id` (PK), `roll_number` (UNIQUE), `full_name`, `email` (UNIQUE), `department_id` (FK → `departments`), `semester` (`CHECK (semester BETWEEN 1 AND 8)`), `section` (`CHECK (section IN ('A','B','C','D'))`), `admission_year` (`CHECK (admission_year >= 2000)`), `is_active`.
4. **`subjects`** — `subject_id` (PK), `subject_code` (UNIQUE), `subject_name`, `department_id` (FK → `departments`), `semester` (`CHECK (semester BETWEEN 1 AND 8)`), `credits` (`CHECK (credits BETWEEN 1 AND 6)`), `faculty_id` (FK → `faculty`).
5. **`enrollments`** — `enrollment_id` (PK), `student_id` (FK → `students`), `subject_id` (FK → `subjects`), `academic_year`, `UNIQUE (student_id, subject_id, academic_year)`.
6. **`attendance`** — `attendance_id` (PK), `student_id` (FK → `students`), `subject_id` (FK → `subjects`), `marked_by_faculty_id` (FK → `faculty`), `attendance_date`, `session_slot` (`CHECK (session_slot BETWEEN 1 AND 8)`), `status` (`ENUM('PRESENT','ABSENT','LATE','EXCUSED')`), `remarks`, `UNIQUE (student_id, subject_id, attendance_date, session_slot)`.

**Database Application Integration Example (`app/routes/attendance.py`):**
The Flask application records an entire lecture roster atomically inside `execute_tx()` using parameterized SQL (`executemany` with `ON DUPLICATE KEY UPDATE`), ordered by `student_id` to prevent deadlocks:

```sql
INSERT INTO attendance
    (student_id, subject_id, marked_by_faculty_id, attendance_date, session_slot, status, remarks)
VALUES (%s, %s, %s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE
    marked_by_faculty_id = VALUES(marked_by_faculty_id),
    status = VALUES(status),
    remarks = VALUES(remarks);
```

---

## 9. Normalization Explanation (1NF → 2NF → 3NF / BCNF)

- **1NF (Atomic Domains & Primary Keys):** Every column stores a single atomic value and every table defines a primary key; no repeating date columns or comma-separated subject lists exist.
- **2NF (Full Functional Dependency):** Every table uses a single-column primary key (`department_id`, `faculty_id`, `student_id`, `subject_id`, `enrollment_id`, `attendance_id`), and composite uniqueness is enforced via `UNIQUE` constraints. Non-key attributes depend on the entire key (e.g., `subject_name` and `credits` live in `subjects`, not in `enrollments` or `attendance`).
- **3NF & BCNF (Zero Transitive Dependencies):** Every non-trivial functional dependency `X → Y` has a superkey `X` as its determinant:
  - `department_code` and `department_name` live only in `departments`, eliminating transitive dependencies from `students`, `faculty`, and `subjects`.
  - Faculty contact details live only in `faculty`; `subjects` and `attendance` reference `faculty_id` / `marked_by_faculty_id`.
  - Attendance percentages are computed dynamically from `attendance` rather than stored as redundant summary columns.
- Full functional dependencies (`FD1–FD6`) and all 9 foreign-key definitions are documented in [database/er_diagram.md](file:///c:/Anubhav/Attendance%20Planner/database/er_diagram.md).

---

## 10. Advanced SQL Concepts Demonstrated (Joins, Subqueries & Views)

Implemented in [01_joins_and_subqueries.sql](file:///c:/Anubhav/Attendance%20Planner/database/demos/01_joins_and_subqueries.sql) and [02_views_and_normalization.sql](file:///c:/Anubhav/Attendance%20Planner/database/demos/02_views_and_normalization.sql):

### `INNER JOIN` & `LEFT JOIN`
```sql
-- LEFT JOIN keeps enrolled subjects even when 0 classes have been marked yet (e.g., CS503)
SELECT
    s.roll_number,
    sub.subject_code,
    COUNT(a.attendance_id) AS total_classes,
    ROUND(COALESCE(
        100.0 * SUM(CASE WHEN a.status IN ('PRESENT', 'LATE', 'EXCUSED') THEN 1 ELSE 0 END)
        / NULLIF(COUNT(a.attendance_id), 0), 0.00
    ), 2) AS attendance_pct
FROM enrollments e
INNER JOIN students s ON e.student_id = s.student_id
INNER JOIN subjects sub ON e.subject_id = sub.subject_id
LEFT JOIN attendance a ON a.student_id = e.student_id AND a.subject_id = e.subject_id
GROUP BY s.student_id, s.roll_number, sub.subject_id, sub.subject_code;
```

### Scalar, Correlated, `IN`, and `EXISTS` Subqueries
```sql
-- Correlated subquery: students whose overall attendance % is below their own department average
SELECT s.roll_number, s.full_name, d.department_code,
       ROUND(100.0 * SUM(CASE WHEN a.status IN ('PRESENT','LATE','EXCUSED') THEN 1 ELSE 0 END)
             / NULLIF(COUNT(a.attendance_id), 0), 2) AS student_pct
FROM students s
INNER JOIN departments d ON s.department_id = d.department_id
INNER JOIN attendance a ON a.student_id = s.student_id
GROUP BY s.student_id, s.roll_number, s.full_name, s.department_id, d.department_code
HAVING student_pct < (
    SELECT 100.0 * SUM(CASE WHEN a2.status IN ('PRESENT','LATE','EXCUSED') THEN 1 ELSE 0 END)
           / NULLIF(COUNT(a2.attendance_id), 0)
    FROM students s2
    INNER JOIN attendance a2 ON a2.student_id = s2.student_id
    WHERE s2.department_id = s.department_id
);

-- EXISTS subquery: faculty who have recorded at least one ABSENT entry
SELECT f.employee_code, f.full_name
FROM faculty f
WHERE EXISTS (
    SELECT 1 FROM attendance a
    WHERE a.marked_by_faculty_id = f.faculty_id AND a.status = 'ABSENT'
);
```

### Views (`v_student_attendance_summary`, `v_low_attendance_alerts`, `v_subject_attendance_summary`)
```sql
CREATE OR REPLACE VIEW v_low_attendance_alerts AS
SELECT *
FROM v_student_attendance_summary
WHERE total_sessions > 0
  AND attendance_pct < 75.00;
```

---

## 11. ACID and Concurrency Demonstrations

### ACID Transactions ([03_acid_transactions.sql](file:///c:/Anubhav/Attendance%20Planner/database/demos/03_acid_transactions.sql))
```sql
START TRANSACTION;
INSERT INTO attendance (student_id, subject_id, marked_by_faculty_id, attendance_date, session_slot, status, remarks)
VALUES (1, 1, 1, '2026-12-12', 2, 'PRESENT', 'ACID demo valid row 1'),
       (2, 1, 1, '2026-12-12', 2, 'PRESENT', 'ACID demo valid row 2')
ON DUPLICATE KEY UPDATE status = VALUES(status), remarks = VALUES(remarks);
SAVEPOINT after_valid_batch;
INSERT INTO attendance (student_id, subject_id, marked_by_faculty_id, attendance_date, session_slot, status, remarks)
VALUES (3, 1, 1, '2026-12-12', 2, 'ABSENT', 'Rolled back to savepoint');
ROLLBACK TO SAVEPOINT after_valid_batch;
COMMIT;
```
- **Consistency & Rollback:** Violating `CHECK (session_slot BETWEEN 1 AND 8)` raises `MySQL 3819`, and `ROLLBACK` ensures partial batch rows never persist.
- **Durability:** Verified from a second independent connection immediately after `COMMIT`.

### Concurrency Control & InnoDB Row-Level Locking ([04_concurrency_locking.sql](file:///c:/Anubhav/Attendance%20Planner/database/demos/04_concurrency_locking.sql))
```sql
-- Session A (Tab 1): Acquires an exclusive record lock (X,REC_NOT_GAP) on uq_attendance_session
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;
START TRANSACTION;
SELECT attendance_id, student_id, status, remarks
FROM attendance
WHERE student_id = 1 AND subject_id = 1 AND attendance_date = '2026-12-01' AND session_slot = 1
FOR UPDATE;

-- Session B (Tab 2): MVCC non-locking SELECT succeeds immediately; FOR UPDATE on student_id=2 succeeds
-- immediately; FOR UPDATE NOWAIT on student_id=1 fails fast with MySQL 3572; blocking FOR UPDATE
-- waits in performance_schema.data_locks (LOCK_STATUS = 'WAITING') until Session A COMMITs.
```

---

## 12. Application Modules

| Module | File(s) | Responsibility |
|---|---|---|
| **App Factory & Errors** | [app/\_\_init\_\_.py](file:///c:/Anubhav/Attendance%20Planner/app/__init__.py), [config.py](file:///c:/Anubhav/Attendance%20Planner/config.py), [run.py](file:///c:/Anubhav/Attendance%20Planner/run.py) | Loads `.env` config, registers blueprints, handles `404` & `500` errors |
| **Database & Analytics** | [app/db.py](file:///c:/Anubhav/Attendance%20Planner/app/db.py), [app/analytics.py](file:///c:/Anubhav/Attendance%20Planner/app/analytics.py) | Connection lifecycle (`g.db`), `execute_tx`, `/health/db`, fanout-free SQL aggregations |
| **Dashboard & Charts** | [app/routes/main.py](file:///c:/Anubhav/Attendance%20Planner/app/routes/main.py), [dashboard.html](file:///c:/Anubhav/Attendance%20Planner/app/templates/dashboard.html), [dashboard.js](file:///c:/Anubhav/Attendance%20Planner/app/static/js/dashboard.js) | KPI cards, `/api/analytics/*` JSON APIs, 4 interactive Chart.js visualizations |
| **Students** | [app/routes/students.py](file:///c:/Anubhav/Attendance%20Planner/app/routes/students.py), [students.html](file:///c:/Anubhav/Attendance%20Planner/app/templates/students.html) | Student registration, dept/semester filters, quick search, active/inactive toggle |
| **Subjects & Enrollment** | [app/routes/subjects.py](file:///c:/Anubhav/Attendance%20Planner/app/routes/subjects.py), [subjects.html](file:///c:/Anubhav/Attendance%20Planner/app/templates/subjects.html) | Subject creation, faculty assignment, and `(student, subject, year)` enrollment |
| **Attendance Marking** | [app/routes/attendance.py](file:///c:/Anubhav/Attendance%20Planner/app/routes/attendance.py), [attendance.html](file:///c:/Anubhav/Attendance%20Planner/app/templates/attendance.html) | Session roster loading, bulk mark buttons, atomic transactional upsert |
| **Reports & Export** | [app/routes/reports.py](file:///c:/Anubhav/Attendance%20Planner/app/routes/reports.py), [reports.html](file:///c:/Anubhav/Attendance%20Planner/app/templates/reports.html) | Filtered student-subject attendance percentages, shortage filter, CSV download |

---

## 13. Testing Results

| Test Suite | Scope | Observed Outcome |
|---|---|---|
| **Mocked / Isolated Unit Tests** ([tests/test_app.py](file:///c:/Anubhav/Attendance%20Planner/tests/test_app.py)) | Blueprints, `/health/db` (`503`/`200`), `/api/analytics/*` (`503`/`200`), `404` HTML/JSON handlers, invalid date/slot handling, chart assets, SQL artifact presence | **`10 / 10` PASS** (`0.213s`) |
| **Live Database Functional Suite** | `/health/db`, Dashboard, Student CRUD + constraints, Subject CRUD + FK checks, Enrollment + duplicate rejection, Attendance marking + validation, Reports & CSV export, `execute_tx` rollback, cleanup | **All 15 live checks PASS** (baseline preserved: `3` depts, `4` faculty, `8` students, `5` subjects, `17` enrollments, `40` attendance) |
| **Live Analytics & SQL Consistency Suite** | `/api/analytics/dashboard`, daily/weekly/monthly trends (`40` records), distribution sum (`40`), empty semester handling (`99`), parity with `v_subject_attendance_summary` | **All checks PASS** on MySQL `8.4.9` |
| **Live DBMS Concept Verification** | `01_joins_and_subqueries.sql`, `02_views_and_normalization.sql`, `03_acid_transactions.sql`, 2-session `SELECT ... FOR UPDATE` & `performance_schema.data_locks` | **All 5 concepts PASS** on MySQL `8.4.9` |

---

## 14. Screenshots Placeholders

*(Capture these from `http://127.0.0.1:5000` and MySQL Workbench before final print/PDF binding; no screenshots are fabricated in this report.)*

1. **[Figure 1 — Graphite Ember Analytics Dashboard (`/`)]** — 4 KPI glass cards, Attendance Trend (Daily/Weekly/Monthly line chart), Status Distribution doughnut (`40` marked), Department Comparison bar chart, and Subject Performance chart with coral shortage highlight.
2. **[Figure 2 — Student Management (`/students/`)]** — Add Student glass form, department/semester filters, and Student Directory table.
3. **[Figure 3 — Subjects & Enrollment (`/subjects/`)]** — Add Subject form, Enroll Student form, and Subject Catalog table.
4. **[Figure 4 — Mark Session Attendance (`/attendance/`)]** — Session selector, bulk `All Present` / `All Absent` controls, status-colored dropdowns, live counter, and atomic save button.
5. **[Figure 5 — Attendance Reports & CSV Export (`/reports/`)]** — Department/Subject/Shortage filters, percentage progress bars, and Export CSV button.
6. **[Figure 6 — MySQL Workbench Execution & View / Lock Outputs]** — Query results of `database/schema.sql`, `v_low_attendance_alerts`, and two-tab `performance_schema.data_locks`.

---

## 15. Conclusion and Future Scope

### Conclusion
The Attendance Management System delivers a complete, normalized (3NF/BCNF) MySQL 8.4.9 database paired with a Graphite Ember Flask analytics dashboard. All core functional workflows, interactive charts, and all five DBMS syllabus concepts have been implemented and verified live against MySQL 8.4.9.

### Future Scope
1. **Role-Based Authentication:** Separate Admin, Faculty, and Student login sessions with subject-scoped permissions.
2. **Automated Shortage Notifications:** Scheduled email/SMS alerts when a student's attendance falls below 75%.
3. **Timetable & Leave Workflow:** Integrate weekly class timetables and medical/on-duty leave approvals.
4. **Data Directory Separation (Deployment Hygiene):** Before pushing to a shared Git remote, relocate MySQL's `Data/`, `Uploads/`, and `my.ini` out of the workspace to `C:\ProgramData\MySQL\MySQL Server 8.4` (currently excluded locally via `.gitignore` and excluded from submission ZIPs).
