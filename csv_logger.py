"""
csv_logger.py
-------------
Appends monitoring results to a CSV file. Kept as its own tiny module
(rather than folded into database.py) because CSV logging and SQLite
persistence are two independent storage backends with different failure
modes and formats - the caller can use either or both.
"""

from __future__ import annotations

import csv
import os
from typing import Any, Dict, List

from logger import get_logger

logger = get_logger(__name__)

FIELDNAMES = ["timestamp", "api_name", "url", "response_time", "status_code", "success", "error_message"]


class CsvLogger:
    """Appends monitoring records to a CSV file, writing a header only once."""

    def __init__(self, csv_path: str = "data/api_metrics.csv") -> None:
        self.csv_path = csv_path
        os.makedirs(os.path.dirname(csv_path) or ".", exist_ok=True)
        self._ensure_header()

    def _ensure_header(self) -> None:
        file_exists = os.path.isfile(self.csv_path) and os.path.getsize(self.csv_path) > 0
        if not file_exists:
            with open(self.csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
                writer.writeheader()

    def append(self, record: Dict[str, Any]) -> None:
        """Append a single record dict to the CSV file."""
        try:
            with open(self.csv_path, "a", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
                writer.writerow({key: record.get(key) for key in FIELDNAMES})
        except OSError:
            logger.exception("Failed to append record to CSV file '%s'.", self.csv_path)

    def append_many(self, records: List[Dict[str, Any]]) -> None:
        for record in records:
            self.append(record)

    def read_all(self) -> List[Dict[str, Any]]:
        """Read every record back from the CSV file as a list of dicts."""
        if not os.path.isfile(self.csv_path):
            return []
        with open(self.csv_path, "r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = []
            for row in reader:
                row["response_time"] = float(row["response_time"]) if row["response_time"] else None
                row["status_code"] = int(row["status_code"]) if row["status_code"] else None
                row["success"] = row["success"] in ("1", "True", "true")
                rows.append(row)
            return rows
