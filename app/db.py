"""MySQL connection management and transaction helpers using mysql-connector-python."""

from collections.abc import Callable
from typing import Any
from flask import current_app, g
import mysql.connector
from mysql.connector import Error as MySQLError

EXPECTED_TABLES = (
    "departments",
    "faculty",
    "students",
    "subjects",
    "enrollments",
    "attendance",
)

PLACEHOLDER_PASSWORDS = {"", "replace-with-your-mysql-password"}


def _db_config() -> dict[str, Any]:
    """Build non-logged MySQL connection keyword arguments from Flask config."""
    cfg = current_app.config
    return {
        "host": cfg["DB_HOST"],
        "port": cfg["DB_PORT"],
        "database": cfg["DB_NAME"],
        "user": cfg["DB_USER"],
        "password": cfg["DB_PASSWORD"],
        "connection_timeout": 5,
        "autocommit": False,
        "use_pure": True,
    }


def is_db_configured() -> bool:
    """Return True when DB_PASSWORD has been set to a non-placeholder value."""
    pwd = current_app.config.get("DB_PASSWORD", "")
    return bool(pwd) and pwd not in PLACEHOLDER_PASSWORDS


def get_db() -> mysql.connector.MySQLConnection:
    """Return a request-scoped MySQL connection stored on flask.g."""
    if "db" not in g:
        g.db = mysql.connector.connect(**_db_config())
    return g.db


def close_db(_error: BaseException | None = None) -> None:
    """Close the request-scoped MySQL connection if open."""
    conn = g.pop("db", None)
    if conn is not None and conn.is_connected():
        conn.close()


def fetch_all(query: str, params: tuple[Any, ...] | None = None) -> list[dict[str, Any]]:
    """Execute a read-only SELECT query and return all rows as dictionaries."""
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(query, params or ())
        return cursor.fetchall()
    finally:
        cursor.close()


def fetch_one(query: str, params: tuple[Any, ...] | None = None) -> dict[str, Any] | None:
    """Execute a read-only SELECT query and return a single dictionary row."""
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(query, params or ())
        return cursor.fetchone()
    finally:
        cursor.close()


def execute_tx(work: Callable[[Any], Any]) -> Any:
    """Run a database mutation inside an explicit InnoDB transaction."""
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        if not conn.in_transaction:
            conn.start_transaction()
        result = work(cursor)
        conn.commit()
        return result
    except Exception:
        if conn.is_connected() and conn.in_transaction:
            conn.rollback()
        raise
    finally:
        cursor.close()


def test_db_connection() -> dict[str, Any]:
    """Check MySQL connectivity and schema readiness without exposing credentials."""
    cfg = current_app.config
    status: dict[str, Any] = {
        "ok": False,
        "configured": is_db_configured(),
        "host": cfg["DB_HOST"],
        "port": cfg["DB_PORT"],
        "database": cfg["DB_NAME"],
        "server_version": None,
        "schema_ready": False,
        "missing_tables": list(EXPECTED_TABLES),
        "error": None,
    }

    if not status["configured"]:
        status["error"] = (
            "Database credentials are not configured yet. Copy .env.example to .env "
            "and set DB_PASSWORD locally."
        )
        return status

    conn = None
    cursor = None
    try:
        # Connect without requiring the target database first so missing schema is reported clearly.
        params = _db_config()
        target_db = params.pop("database")
        conn = mysql.connector.connect(**params)
        cursor = conn.cursor()
        cursor.execute("SELECT VERSION()")
        row = cursor.fetchone()
        status["server_version"] = row[0] if row else None

        cursor.execute("SHOW DATABASES LIKE %s", (target_db,))
        db_exists = cursor.fetchone() is not None
        if not db_exists:
            status["ok"] = True
            status["error"] = (
                f"Connected to MySQL {status['server_version']}, but database "
                f"'{target_db}' does not exist yet. Run database/schema.sql in Workbench."
            )
            return status

        cursor.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = %s",
            (target_db,),
        )
        present = {r[0].lower() for r in cursor.fetchall()}
        missing = [t for t in EXPECTED_TABLES if t not in present]
        status["missing_tables"] = missing
        status["schema_ready"] = len(missing) == 0
        status["ok"] = True
        if missing:
            status["error"] = (
                f"Connected to '{target_db}', missing tables: {', '.join(missing)}. "
                "Execute database/schema.sql in MySQL Workbench."
            )
        return status
    except MySQLError as exc:
        status["error"] = f"MySQL error ({exc.errno}): {exc.msg}"
        return status
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()
