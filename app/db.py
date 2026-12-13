"""MySQL connection management, TLS configuration, and transaction helpers."""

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


def _is_restricted_env() -> bool:
    """Return True in production or public demo mode where internals must stay hidden."""
    cfg = current_app.config
    return bool(cfg.get("DEMO_MODE") or cfg.get("APP_ENV") == "production")


def _db_config() -> dict[str, Any]:
    """Build non-logged MySQL connection keyword arguments from Flask config."""
    cfg = current_app.config
    params: dict[str, Any] = {
        "host": cfg["DB_HOST"],
        "port": cfg["DB_PORT"],
        "database": cfg["DB_NAME"],
        "user": cfg["DB_USER"],
        "password": cfg["DB_PASSWORD"],
        "connection_timeout": 5,
        "autocommit": False,
        "use_pure": True,
    }
    if cfg.get("DB_SSL_DISABLED"):
        params["ssl_disabled"] = True
    elif cfg.get("DB_SSL_CA"):
        params["ssl_ca"] = cfg["DB_SSL_CA"]
        params["ssl_verify_cert"] = bool(cfg.get("DB_SSL_VERIFY_CERT", True))
    return params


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
    restricted = _is_restricted_env()
    status: dict[str, Any] = {
        "ok": False,
        "configured": is_db_configured(),
        "host": None if restricted else cfg["DB_HOST"],
        "port": None if restricted else cfg["DB_PORT"],
        "database": None if restricted else cfg["DB_NAME"],
        "server_version": None,
        "schema_ready": False,
        "missing_tables": [] if restricted else list(EXPECTED_TABLES),
        "error": None,
        "demo_mode": bool(cfg.get("DEMO_MODE")),
    }

    if not status["configured"]:
        status["error"] = (
            "Database service is not configured."
            if restricted
            else "Database credentials are not configured yet. Copy .env.example to .env and set DB_PASSWORD locally."
        )
        return status

    conn = None
    cursor = None
    try:
        conn = mysql.connector.connect(**_db_config())
        cursor = conn.cursor()
        if not restricted:
            cursor.execute("SELECT VERSION()")
            row = cursor.fetchone()
            status["server_version"] = row[0] if row else None

        cursor.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = DATABASE()"
        )
        present = {r[0].lower() for r in cursor.fetchall()}
        missing = [t for t in EXPECTED_TABLES if t not in present]
        if not restricted:
            status["missing_tables"] = missing
        status["schema_ready"] = len(missing) == 0
        status["ok"] = True
        if missing:
            status["error"] = (
                "Database schema is not initialized."
                if restricted
                else (
                    f"Connected to '{cfg['DB_NAME']}', missing tables: {', '.join(missing)}. "
                    "Execute database/schema.sql in MySQL Workbench."
                )
            )
        return status
    except MySQLError as exc:
        status["error"] = (
            "Database connection is temporarily unavailable."
            if restricted
            else f"MySQL error ({exc.errno}): {exc.msg}"
        )
        return status
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def public_health_payload(status: dict[str, Any]) -> dict[str, Any]:
    """Return a minimal /health/db JSON payload safe for public exposure."""
    if _is_restricted_env():
        healthy = bool(status["ok"] and status["schema_ready"])
        return {
            "ok": healthy,
            "status": "healthy" if healthy else "unavailable",
            "schema_ready": bool(status["schema_ready"]),
            "demo_mode": bool(status.get("demo_mode")),
        }
    return status
