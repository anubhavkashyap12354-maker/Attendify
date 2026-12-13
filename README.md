# Attendify

## Attendance Management System (Attendance Planner 2.0)

College DBMS project built with **MySQL 8.4.9 (InnoDB)**, **Python 3.11 (Flask 3.1.3)**, **HTML5**, **CSS3**, **Vanilla JavaScript**, and **Chart.js 4.4.7** (Graphite Ember dark glassmorphism theme).

## Project Structure

- `app/` — Flask application factory (`app/__init__.py`), MySQL connector layer (`app/db.py`), real-time analytics queries (`app/analytics.py`), route blueprints (`app/routes/`), Jinja2 templates (`app/templates/`), and static CSS/JS assets including offline `app/static/js/vendor/chart.umd.min.js`
- `database/er_diagram.md` — 3NF/BCNF ER diagram specification, functional dependencies, 9 foreign keys, and 3 views
- `database/schema.sql` — Non-destructive MySQL 8.4 schema (`departments`, `faculty`, `students`, `subjects`, `enrollments`, `attendance`) and idempotent sample data
- `database/demos/` — Modular DBMS syllabus demonstrations:
  - `01_joins_and_subqueries.sql` — `INNER JOIN`, `LEFT JOIN`, scalar, `IN`, correlated, and `EXISTS` subqueries
  - `02_views_and_normalization.sql` — `v_student_attendance_summary`, `v_low_attendance_alerts`, `v_subject_attendance_summary`, and 3NF integrity checks
  - `03_acid_transactions.sql` — `START TRANSACTION`, `SAVEPOINT`, `ROLLBACK TO`, `COMMIT`, and `CHECK` constraint rollback
  - `04_concurrency_locking.sql` — Two-session InnoDB row-level locking (`SELECT ... FOR UPDATE`, MVCC reads, `NOWAIT`, `performance_schema.data_locks`)
- `docs/PROJECT_REPORT.md` — Complete DBMS project submission report
- `tests/test_app.py` — Automated `unittest` suite (`10` tests)
- `config.py`, `run.py`, `.env.example`, `.gitignore`, `requirements.txt`

## Prerequisites

- **Python:** 3.11+
- **MySQL:** MySQL Community Server 8.4 LTS running on `localhost:3306`
- **MySQL Workbench:** 8.0 CE (for running SQL scripts and two-tab concurrency demos)

## Installation & Configuration

1. **Create and activate a virtual environment (Windows Command Prompt):**
   ```bat
   python -m venv .venv
   .venv\Scripts\activate.bat
   ```
   *(If PowerShell blocks `Activate.ps1`, use `.venv\Scripts\activate.bat` in `cmd` or invoke `.venv\Scripts\python.exe` directly.)*
2. **Install Python dependencies:**
   ```bat
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
3. **Configure environment variables locally (never commit `.env`):**
   - Copy `.env.example` to `.env`.
   - Set `SECRET_KEY`, `DB_HOST=localhost`, `DB_PORT=3306`, `DB_NAME=attendance_planner`, `DB_USER=root`, and your local `DB_PASSWORD`.
4. **Initialize the database schema:**
   - Open `database/schema.sql` in **MySQL Workbench** (connected to `root@localhost:3306`) and execute the script.

## Running the Application

Start the Flask server inside `.venv`:

```bat
.venv\Scripts\python.exe run.py
```

Open in your browser:
- Dashboard & Interactive Analytics: `http://127.0.0.1:5000/`
- Students: `http://127.0.0.1:5000/students/`
- Subjects & Enrollment: `http://127.0.0.1:5000/subjects/`
- Mark Attendance: `http://127.0.0.1:5000/attendance/`
- Attendance Reports & CSV Export: `http://127.0.0.1:5000/reports/`
- Database Health JSON: `http://127.0.0.1:5000/health/db`
- Analytics JSON API: `/api/analytics/dashboard`, `/api/analytics/trend`, `/api/analytics/departments`, `/api/analytics/subjects`

## Running the DBMS SQL Demonstrations

In **MySQL Workbench** (or `mysql` CLI):
1. Execute `database/demos/01_joins_and_subqueries.sql` to run all `JOIN` and subquery demonstrations.
2. Execute `database/demos/02_views_and_normalization.sql` to create/query the 3 views and run 3NF integrity checks.
3. Execute `database/demos/03_acid_transactions.sql` to demonstrate `SAVEPOINT`, `ROLLBACK TO`, and `COMMIT` (the script cleans up its temporary demo rows cleanly).
4. For `database/demos/04_concurrency_locking.sql`, open **two separate query tabs** in MySQL Workbench: run the `SESSION A` block up to `SELECT ... FOR UPDATE` in Tab 1 (do not commit yet), run the `SESSION B` queries in Tab 2 to observe MVCC snapshot reads vs. row-level lock blocking (`NOWAIT` / `performance_schema.data_locks`), then run `COMMIT` in Tab 1.

## Running Automated Tests

```bat
.venv\Scripts\python.exe -m unittest discover -s tests -v
```
