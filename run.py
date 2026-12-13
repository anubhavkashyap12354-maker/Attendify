"""WSGI and local development entry point for the Attendance Management System."""

import os
from app import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000") or "5000")
    host = os.getenv("HOST", "0.0.0.0" if os.getenv("PORT") else "127.0.0.1")
    app.run(host=host, port=port, debug=app.config["DEBUG"])
