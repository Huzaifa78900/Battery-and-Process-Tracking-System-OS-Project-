"""
PowerGuard OS Monitor - Database Manager
Handles SQLite database operations for settings, wishlist, and logs.
"""

import sqlite3
import os
import datetime
from utils.logger import get_logger

logger = get_logger(__name__)

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "powerguard.db")


class DatabaseManager:
    """Manages all SQLite database operations."""

    def __init__(self):
        self.db_path = DB_PATH
        self._init_db()

    def _get_connection(self):
        """Create and return a database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Initialize all required database tables."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()

                # Wishlist / Protected processes
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS wishlist (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        process_name TEXT NOT NULL UNIQUE,
                        description TEXT,
                        added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                # Optimization logs
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS optimization_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        action TEXT NOT NULL,
                        process_name TEXT,
                        pid INTEGER,
                        reason TEXT,
                        battery_level REAL
                    )
                """)

                # Battery history
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS battery_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        percentage REAL NOT NULL,
                        is_charging INTEGER NOT NULL,
                        discharge_rate REAL
                    )
                """)

                # App settings
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS settings (
                        key TEXT PRIMARY KEY,
                        value TEXT NOT NULL,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                # Insert default settings if not present
                defaults = [
                    ("theme", "dark"),
                    ("refresh_interval", "3"),
                    ("auto_optimize", "true"),
                    ("notify_battery_low", "true"),
                    ("battery_warning_threshold", "30"),
                    ("battery_critical_threshold", "15"),
                    ("minimize_to_tray", "true"),
                ]
                for key, value in defaults:
                    cursor.execute(
                        "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                        (key, value)
                    )

                # Default wishlist entries
                defaults_wishlist = [
                    ("explorer.exe", "Windows Shell"),
                    ("svchost.exe", "Windows Service Host"),
                    ("csrss.exe", "Client Server Runtime"),
                    ("winlogon.exe", "Windows Logon"),
                    ("lsass.exe", "Local Security Authority"),
                ]
                for name, desc in defaults_wishlist:
                    cursor.execute(
                        "INSERT OR IGNORE INTO wishlist (process_name, description) VALUES (?, ?)",
                        (name, desc)
                    )

                conn.commit()
                logger.info("Database initialized successfully.")
        except Exception as e:
            logger.error(f"Database initialization error: {e}")

    # ── Wishlist ────────────────────────────────────────────────────────────

    def get_wishlist(self):
        """Return all protected process names."""
        with self._get_connection() as conn:
            rows = conn.execute("SELECT * FROM wishlist ORDER BY process_name").fetchall()
            return [dict(r) for r in rows]

    def add_to_wishlist(self, process_name: str, description: str = ""):
        """Add a process to the wishlist."""
        try:
            with self._get_connection() as conn:
                conn.execute(
                    "INSERT OR IGNORE INTO wishlist (process_name, description) VALUES (?, ?)",
                    (process_name.lower(), description)
                )
                conn.commit()
                return True
        except Exception as e:
            logger.error(f"Add wishlist error: {e}")
            return False

    def remove_from_wishlist(self, process_name: str):
        """Remove a process from the wishlist."""
        try:
            with self._get_connection() as conn:
                conn.execute("DELETE FROM wishlist WHERE process_name = ?", (process_name.lower(),))
                conn.commit()
                return True
        except Exception as e:
            logger.error(f"Remove wishlist error: {e}")
            return False

    def is_in_wishlist(self, process_name: str) -> bool:
        """Check if a process is in the wishlist."""
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT 1 FROM wishlist WHERE process_name = ?",
                (process_name.lower(),)
            ).fetchone()
            return row is not None

    # ── Logs ─────────────────────────────────────────────────────────────────

    def add_log(self, action: str, process_name: str = None, pid: int = None,
                reason: str = None, battery_level: float = None):
        """Log an optimization action."""
        try:
            with self._get_connection() as conn:
                conn.execute(
                    """INSERT INTO optimization_logs
                       (action, process_name, pid, reason, battery_level)
                       VALUES (?, ?, ?, ?, ?)""",
                    (action, process_name, pid, reason, battery_level)
                )
                conn.commit()
        except Exception as e:
            logger.error(f"Log insert error: {e}")

    def get_logs(self, limit: int = 200):
        """Return recent optimization logs."""
        with self._get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM optimization_logs ORDER BY timestamp DESC LIMIT ?", (limit,)
            ).fetchall()
            return [dict(r) for r in rows]

    # ── Battery History ───────────────────────────────────────────────────────

    def add_battery_snapshot(self, percentage: float, is_charging: bool, discharge_rate: float = None):
        """Store a battery reading."""
        try:
            with self._get_connection() as conn:
                conn.execute(
                    "INSERT INTO battery_history (percentage, is_charging, discharge_rate) VALUES (?, ?, ?)",
                    (percentage, int(is_charging), discharge_rate)
                )
                conn.commit()
        except Exception as e:
            logger.error(f"Battery snapshot error: {e}")

    def get_battery_history(self, limit: int = 60):
        """Return recent battery history."""
        with self._get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM battery_history ORDER BY timestamp DESC LIMIT ?", (limit,)
            ).fetchall()
            return [dict(r) for r in reversed(rows)]

    # ── Settings ─────────────────────────────────────────────────────────────

    def get_setting(self, key: str, default=None):
        """Get a setting value."""
        with self._get_connection() as conn:
            row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
            return row["value"] if row else default

    def set_setting(self, key: str, value: str):
        """Save a setting value."""
        try:
            with self._get_connection() as conn:
                conn.execute(
                    "INSERT OR REPLACE INTO settings (key, value, updated_at) VALUES (?, ?, ?)",
                    (key, value, datetime.datetime.now().isoformat())
                )
                conn.commit()
        except Exception as e:
            logger.error(f"Setting save error: {e}")
