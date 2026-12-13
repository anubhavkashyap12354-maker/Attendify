# Attendance Management System — ER Diagram & 3NF Specification

## 1. Entities, Attributes & Keys

| Entity | Primary Key | Key Attributes & Constraints | Foreign Keys |
|---|---|---|---|
| `departments` | `department_id` | `department_code` (`UNIQUE`, `NOT NULL`), `department_name` (`UNIQUE`, `NOT NULL`), `created_at` | — |
| `faculty` | `faculty_id` | `employee_code` (`UNIQUE`, `NOT NULL`), `full_name` (`NOT NULL`), `email` (`UNIQUE`, `NOT NULL`), `phone`, `designation`, `is_active`, `created_at` | `department_id` → `departments(department_id)` |
| `students` | `student_id` | `roll_number` (`UNIQUE`, `NOT NULL`), `full_name` (`NOT NULL`), `email` (`UNIQUE`, `NOT NULL`), `semester` (`1..8`), `section` (`A..D`), `admission_year`, `is_active`, `created_at` | `department_id` → `departments(department_id)` |
| `subjects` | `subject_id` | `subject_code` (`UNIQUE`, `NOT NULL`), `subject_name` (`NOT NULL`), `semester` (`1..8`), `credits` (`1..6`), `created_at` | `department_id` → `departments(department_id)`, `faculty_id` → `faculty(faculty_id)` |
| `enrollments` | `enrollment_id` | `academic_year` (`NOT NULL`), `enrolled_at`, `UNIQUE(student_id, subject_id, academic_year)` | `student_id` → `students(student_id)`, `subject_id` → `subjects(subject_id)` |
| `attendance` | `attendance_id` | `attendance_date` (`NOT NULL`), `session_slot` (`1..8`), `status` (`PRESENT`/`ABSENT`/`LATE`/`EXCUSED`), `remarks`, `marked_at`, `UNIQUE(student_id, subject_id, attendance_date, session_slot)` | `student_id` → `students(student_id)`, `subject_id` → `subjects(subject_id)`, `marked_by_faculty_id` → `faculty(faculty_id)` |

---

## 2. Relationships & Cardinalities

- **`departments` (1) ──< `faculty` (N):** One department employs many faculty members; each faculty member belongs to one department.
- **`departments` (1) ──< `students` (N):** One department admits many students; each student belongs to one department.
- **`departments` (1) ──< `subjects` (N):** One department offers many subjects; each subject is owned by one department.
- **`faculty` (1) ──< `subjects` (N):** One faculty member teaches/coordinates many subjects; each subject has one primary assigned faculty member.
- **`students` (M) ──< `enrollments` >── (N) `subjects`:** Many-to-many relationship resolved via `enrollments` (`1:N` from `students`, `1:N` from `subjects`) per `academic_year`.
- **`students` (1) ──< `attendance` (N):** One student has many attendance records.
- **`subjects` (1) ──< `attendance` (N):** One subject has many attendance records across dates and session slots.
- **`faculty` (1) ──< `attendance` (N):** One faculty member marks many attendance records (`marked_by_faculty_id`).

---

## 3. ER Diagram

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

## 4. Normalization Justification (1NF → 2NF → 3NF)

1. **First Normal Form (1NF):**
   - Every table has a defined primary key (`department_id`, `faculty_id`, `student_id`, `subject_id`, `enrollment_id`, `attendance_id`).
   - All attributes are atomic: there are no repeating groups (such as comma-separated subject lists or date columns inside `students`) and each `(student_id, subject_id, attendance_date, session_slot)` tuple holds a single atomic `status`.
2. **Second Normal Form (2NF):**
   - Every table uses a single-column surrogate primary key (with composite business uniqueness enforced via `UNIQUE` constraints).
   - No non-key attribute depends on only part of a candidate key. For example, `subject_name` and `credits` live in `subjects` rather than in `enrollments` or `attendance`, and `full_name` lives in `students` rather than in `attendance`.
3. **Third Normal Form (3NF):**
   - No transitive dependencies exist (`PK -> non-key A -> non-key B`):
     - `department_code` and `department_name` are separated into `departments`, so `students`, `faculty`, and `subjects` store only `department_id` (`FK`).
     - Faculty contact details (`full_name`, `email`, `designation`) live only in `faculty`, so `subjects` and `attendance` reference `faculty_id` / `marked_by_faculty_id` (`FK`).
     - Attendance percentages are derived dynamically from `attendance` records (or via SQL views/queries) rather than stored as redundant summary columns in `students`.

### Functional Dependencies (FD Summary)

- **`departments`:** `department_id -> department_code, department_name, created_at` (and candidate keys `department_code`, `department_name`)
- **`faculty`:** `faculty_id -> employee_code, full_name, email, phone, designation, department_id, is_active, created_at`
- **`students`:** `student_id -> roll_number, full_name, email, department_id, semester, section, admission_year, is_active, created_at`
- **`subjects`:** `subject_id -> subject_code, subject_name, department_id, semester, credits, faculty_id, created_at`
- **`enrollments`:** `enrollment_id -> student_id, subject_id, academic_year, enrolled_at` and `(student_id, subject_id, academic_year) -> enrollment_id`
- **`attendance`:** `attendance_id -> student_id, subject_id, marked_by_faculty_id, attendance_date, session_slot, status, remarks, marked_at` and `(student_id, subject_id, attendance_date, session_slot) -> attendance_id, marked_by_faculty_id, status, remarks`

Every determinant of every non-trivial FD in all six tables is a superkey, so the schema satisfies **3NF** (and **BCNF**).

---

## 5. Documented Foreign Keys (9 Constraints)

| Constraint Name | Child Table (`Column`) | Referenced Parent Table (`Column`) | Referential Actions |
|---|---|---|---|
| `fk_faculty_department` | `faculty (department_id)` | `departments (department_id)` | `ON UPDATE CASCADE`, `ON DELETE RESTRICT` |
| `fk_students_department` | `students (department_id)` | `departments (department_id)` | `ON UPDATE CASCADE`, `ON DELETE RESTRICT` |
| `fk_subjects_department` | `subjects (department_id)` | `departments (department_id)` | `ON UPDATE CASCADE`, `ON DELETE RESTRICT` |
| `fk_subjects_faculty` | `subjects (faculty_id)` | `faculty (faculty_id)` | `ON UPDATE CASCADE`, `ON DELETE RESTRICT` |
| `fk_enrollments_student` | `enrollments (student_id)` | `students (student_id)` | `ON UPDATE CASCADE`, `ON DELETE CASCADE` |
| `fk_enrollments_subject` | `enrollments (subject_id)` | `subjects (subject_id)` | `ON UPDATE CASCADE`, `ON DELETE CASCADE` |
| `fk_attendance_student` | `attendance (student_id)` | `students (student_id)` | `ON UPDATE CASCADE`, `ON DELETE CASCADE` |
| `fk_attendance_subject` | `attendance (subject_id)` | `subjects (subject_id)` | `ON UPDATE CASCADE`, `ON DELETE CASCADE` |
| `fk_attendance_faculty` | `attendance (marked_by_faculty_id)` | `faculty (faculty_id)` | `ON UPDATE CASCADE`, `ON DELETE RESTRICT` |

---

## 6. Database Views (`database/demos/02_views_and_normalization.sql`)

1. **`v_student_attendance_summary`:** Aggregates `enrollments`, `students`, `departments`, `subjects`, and `attendance` (`LEFT JOIN`) to show `total_sessions`, `present_count`, `late_count`, `excused_count`, `absent_count`, and `attendance_pct` per `(student, subject)` pair.
2. **`v_low_attendance_alerts`:** Filters `v_student_attendance_summary` where `total_sessions > 0` and `attendance_pct < 75.00` to identify shortage cases.
3. **`v_subject_attendance_summary`:** Pre-aggregates `enrollments` and `attendance` independently per subject to report `enrolled_students`, `marked_records`, and `avg_attendance_pct` without join fanout.
