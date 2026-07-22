"""
database.py
-----------
SQLite persistence layer for the API Performance Monitoring System.

Responsible for:
  * Creating the database and schema automatically if it does not exist.
  * Inserting individual request-metric records.
  * Reading back all records as a list of dicts (used by analytics.py).

Kept separate from `monitor.py` so the monitoring logic never needs to know
*how* data is persisted (separation of concerns).
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from typing import Any, Dict, Iterator, List

from logger import get_logger

logger = get_logger(__name__)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS api_metrics (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp       TEXT    NOT NULL,
    api_name        TEXT    NOT NULL,
    url             TEXT    NOT NULL,
    response_time   REAL,
    status_code     INTEGER,
    success         INTEGER NOT NULL,
    error_message   TEXT
);
"""


class Database:
    """Thin wrapper around a SQLite connection for the api_metrics table."""

    def __init__(self, db_path: str = "data/api_monitor.db") -> None:
        self.db_path = db_path
        self._initialize_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _initialize_schema(self) -> None:
        """Create the database file and table if they do not already exist."""
        try:
            with self._connect() as conn:
                conn.execute(_SCHEMA)
            logger.info("Database schema ready at '%s'.", self.db_path)
        except sqlite3.Error:
            logger.exception("Failed to initialize database schema.")
            raise

    def insert_metric(self, record: Dict[str, Any]) -> None:
        """
        Insert one monitoring result into the database.

        `record` is expected to have keys matching the schema columns
        (timestamp, api_name, url, response_time, status_code, success,
        error_message).
        """
        try:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO api_metrics
                        (timestamp, api_name, url, response_time, status_code, success, error_message)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        record.get("timestamp"),
                        record.get("api_name"),
                        record.get("url"),
                        record.get("response_time"),
                        record.get("status_code"),
                        1 if record.get("success") else 0,
                        record.get("error_message"),
                    ),
                )
        except sqlite3.Error:
            logger.exception("Failed to insert metric record into database.")

    def fetch_all(self) -> List[Dict[str, Any]]:
        """Return every stored metric row as a list of plain dictionaries."""
        try:
            with self._connect() as conn:
                rows = conn.execute("SELECT * FROM api_metrics ORDER BY id ASC").fetchall()
                return [dict(row) for row in rows]
        except sqlite3.Error:
            logger.exception("Failed to fetch metrics from database.")
            return []
