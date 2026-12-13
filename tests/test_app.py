"""Unit tests for the Attendance Management System Flask foundation."""

from pathlib import Path
import unittest
from unittest.mock import patch

from app import create_app
from config import TestingConfig

ROOT_DIR = Path(__file__).resolve().parent.parent


class AttendanceAppTestCase(unittest.TestCase):
    """Verify Flask factory, routes, error handlers, DB health endpoint, and SQL files."""

    def setUp(self) -> None:
        self.app = create_app(TestingConfig)
        self.client = self.app.test_client()

    def test_blueprints_registered(self) -> None:
        expected = {"main", "students", "subjects", "attendance", "reports"}
        self.assertTrue(expected.issubset(set(self.app.blueprints.keys())))

    def test_pages_render_gracefully_without_db_credentials(self) -> None:
        for path in ("/", "/students/", "/subjects/", "/attendance/", "/reports/"):
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200, msg=f"Unexpected status on {path}")
            self.assertNotIn(b"replace-with-your-mysql-password", res.data)

    def test_404_handler_html_and_health_json(self) -> None:
        html_res = self.client.get("/does-not-exist")
        self.assertEqual(html_res.status_code, 404)
        self.assertIn(b"Page Not Found", html_res.data)

        json_res = self.client.get("/health/unknown")
        self.assertEqual(json_res.status_code, 404)
        self.assertEqual(json_res.get_json(), {"ok": False, "error": "Endpoint not found"})

    def test_health_db_unconfigured_returns_503(self) -> None:
        res = self.client.get("/health/db")
        self.assertEqual(res.status_code, 503)
        payload = res.get_json()
        self.assertFalse(payload["ok"])
        self.assertFalse(payload["configured"])
        self.assertNotIn("password", payload)

    def test_health_db_mocked_ready_returns_200(self) -> None:
        ready_status = {
            "ok": True,
            "configured": True,
            "host": "localhost",
            "port": 3306,
            "database": "attendance_planner",
            "server_version": "8.4.9",
            "schema_ready": True,
            "missing_tables": [],
            "error": None,
        }
        with patch("app.routes.main.test_db_connection", return_value=ready_status):
            res = self.client.get("/health/db")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.get_json()["schema_ready"])

    def test_attendance_invalid_date_and_slot_mocked_db(self) -> None:
        ready_status = {
            "ok": True,
            "configured": True,
            "host": "localhost",
            "port": 3306,
            "database": "attendance_planner",
            "server_version": "8.4.9",
            "schema_ready": True,
            "missing_tables": [],
            "error": None,
        }
        subjects = [
            {
                "subject_id": 1,
                "subject_code": "CS501",
                "subject_name": "DBMS",
                "faculty_id": 1,
                "faculty_name": "Dr. Meera Kulkarni",
            }
        ]
        with patch("app.routes.attendance.test_db_connection", return_value=ready_status), \
             patch("app.routes.attendance.fetch_all", side_effect=[subjects, []]):
            res = self.client.get("/attendance/?subject_id=1&attendance_date=bad-date&session_slot=99")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Invalid date filter provided", res.data)
        self.assertIn(b"Session slot must be between 1 and 8", res.data)

    def test_analytics_endpoints_unconfigured_return_503(self) -> None:
        for path in (
            "/api/analytics/dashboard",
            "/api/analytics/trend?granularity=weekly",
            "/api/analytics/departments?semester=5",
            "/api/analytics/subjects",
        ):
            res = self.client.get(path)
            self.assertEqual(res.status_code, 503, msg=f"Expected 503 for {path}")
            payload = res.get_json()
            self.assertFalse(payload["ok"])
            self.assertNotIn("password", payload)

    def test_analytics_dashboard_mocked_ready(self) -> None:
        ready_status = {
            "ok": True,
            "configured": True,
            "host": "localhost",
            "port": 3306,
            "database": "attendance_planner",
            "server_version": "8.4.9",
            "schema_ready": True,
            "missing_tables": [],
            "error": None,
        }
        with patch("app.routes.main.test_db_connection", return_value=ready_status), \
             patch("app.routes.main.get_kpi_metrics", return_value={"total_students": 0}), \
             patch("app.routes.main.get_attendance_trend", return_value={"granularity": "daily", "labels": []}), \
             patch("app.routes.main.get_department_comparison", return_value={"departments": []}), \
             patch("app.routes.main.get_status_distribution", return_value={"total_records": 0, "counts": [0, 0, 0, 0]}), \
             patch("app.routes.main.get_subject_performance", return_value={"subjects": []}):
            res = self.client.get("/api/analytics/dashboard")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data["ok"])
        self.assertIn("trend", data)
        self.assertIn("distribution", data)
        self.assertIn("departments", data)
        self.assertIn("subjects", data)

    def test_dashboard_and_chart_assets_present(self) -> None:
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        for canvas_id in (b"trendChart", b"distributionChart", b"departmentChart", b"subjectChart"):
            self.assertIn(canvas_id, res.data)
        self.assertTrue((ROOT_DIR / "app" / "static" / "js" / "vendor" / "chart.umd.min.js").exists())
        self.assertTrue((ROOT_DIR / "app" / "static" / "js" / "dashboard.js").exists())

    def test_sql_artifacts_exist(self) -> None:
        required_files = [
            ROOT_DIR / "database" / "er_diagram.md",
            ROOT_DIR / "database" / "schema.sql",
            ROOT_DIR / "database" / "hosted_init.sql",
            ROOT_DIR / "database" / "demos" / "01_joins_and_subqueries.sql",
            ROOT_DIR / "database" / "demos" / "02_views_and_normalization.sql",
            ROOT_DIR / "database" / "demos" / "03_acid_transactions.sql",
            ROOT_DIR / "database" / "demos" / "04_concurrency_locking.sql",
        ]
        for file_path in required_files:
            self.assertTrue(file_path.exists(), msg=f"Missing {file_path}")

        schema_text = (ROOT_DIR / "database" / "schema.sql").read_text(encoding="utf-8")
        self.assertIn("CREATE DATABASE IF NOT EXISTS attendance_planner", schema_text)
        self.assertNotIn("DROP DATABASE", schema_text.upper())

        hosted_text = (ROOT_DIR / "database" / "hosted_init.sql").read_text(encoding="utf-8")
        hosted_sql = "\n".join(
            line for line in hosted_text.splitlines() if not line.lstrip().startswith("--")
        )
        self.assertNotIn("CREATE DATABASE", hosted_sql.upper())
        self.assertNotIn("USE ", hosted_sql.upper())
        for table in ("departments", "faculty", "students", "subjects", "enrollments", "attendance"):
            self.assertIn(f"CREATE TABLE IF NOT EXISTS {table}", hosted_text)
        for view in ("v_student_attendance_summary", "v_low_attendance_alerts", "v_subject_attendance_summary"):
            self.assertIn(f"CREATE OR REPLACE VIEW {view}", hosted_text)

    def test_demo_mode_blocks_all_write_routes_with_403(self) -> None:
        class DemoTestConfig(TestingConfig):
            DEMO_MODE = True

        demo_app = create_app(DemoTestConfig)
        demo_client = demo_app.test_client()

        for path in (
            "/students/",
            "/students/1/toggle",
            "/subjects/",
            "/subjects/enroll",
            "/attendance/",
        ):
            res = demo_client.post(path, data={"roll_number": "X"})
            self.assertEqual(res.status_code, 403, msg=f"Expected 403 on POST {path}")
            self.assertIn(b"Read-Only", res.data)

        home = demo_client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn(b"Public Demo (Read-Only)", home.data)

    def test_csrf_enforced_and_allows_valid_local_writes(self) -> None:
        # Missing CSRF token must be rejected with 403
        blocked = self.client.post("/students/", data={"roll_number": "99X"})
        self.assertEqual(blocked.status_code, 403)

        # Valid CSRF token from GET form passes security guard and reaches route handler
        page = self.client.get("/students/")
        self.assertEqual(page.status_code, 200)
        html = page.get_data(as_text=True)
        marker = 'name="csrf_token" value="'
        start = html.index(marker) + len(marker)
        token = html[start : html.index('"', start)]

        with patch("app.routes.students.test_db_connection", return_value={"ok": False, "schema_ready": False, "error": "no db"}):
            allowed = self.client.post("/students/", data={"csrf_token": token, "roll_number": "99X"})
        self.assertEqual(allowed.status_code, 200)

    def test_health_db_redacted_in_demo_and_production(self) -> None:
        class ProdDemoConfig(TestingConfig):
            APP_ENV = "production"
            DEMO_MODE = True
            SECRET_KEY = "a" * 64

        prod_app = create_app(ProdDemoConfig)
        prod_client = prod_app.test_client()
        res = prod_client.get("/health/db")
        self.assertEqual(res.status_code, 503)
        payload = res.get_json()
        self.assertEqual(set(payload.keys()), {"ok", "status", "schema_ready", "demo_mode"})
        for forbidden in ("host", "port", "database", "server_version", "missing_tables", "error"):
            self.assertNotIn(forbidden, payload)

    def test_missing_production_secret_key_fails_safely(self) -> None:
        class BadProdConfig(TestingConfig):
            TESTING = False
            APP_ENV = "production"
            DEMO_MODE = True
            SECRET_KEY = "dev-secret-change-in-env"

        with self.assertRaises(RuntimeError):
            create_app(BadProdConfig)


if __name__ == "__main__":
    unittest.main()
