"""Unit tests for csv_logger.py and database.py - CSV logging and DB insertion."""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from csv_logger import CsvLogger
from database import Database


SAMPLE_RECORD = {
    "timestamp": "2026-01-01T00:00:00Z",
    "api_name": "Test API",
    "url": "https://example.com",
    "response_time": 0.512,
    "status_code": 200,
    "success": True,
    "error_message": None,
}


class TestCsvLogger:
    def test_writes_header_once(self, tmp_path):
        csv_path = tmp_path / "metrics.csv"
        logger = CsvLogger(str(csv_path))
        logger.append(SAMPLE_RECORD)
        logger.append(SAMPLE_RECORD)

        with open(csv_path) as f:
            lines = f.readlines()
        # 1 header + 2 data rows
        assert len(lines) == 3
        assert lines[0].startswith("timestamp")

    def test_read_all_round_trips_types(self, tmp_path):
        csv_path = tmp_path / "metrics.csv"
        logger = CsvLogger(str(csv_path))
        logger.append(SAMPLE_RECORD)

        rows = logger.read_all()
        assert len(rows) == 1
        assert rows[0]["response_time"] == 0.512
        assert rows[0]["status_code"] == 200
        assert rows[0]["success"] is True


class TestDatabase:
    def test_creates_schema_on_init(self, tmp_path):
        db_path = tmp_path / "test.db"
        db = Database(str(db_path))
        assert os.path.isfile(db_path)

    def test_insert_and_fetch(self, tmp_path):
        db_path = tmp_path / "test.db"
        db = Database(str(db_path))
        db.insert_metric(SAMPLE_RECORD)

        rows = db.fetch_all()
        assert len(rows) == 1
        assert rows[0]["api_name"] == "Test API"
        assert rows[0]["success"] == 1

    def test_insert_does_not_raise_on_bad_record(self, tmp_path):
        db_path = tmp_path / "test.db"
        db = Database(str(db_path))
        # Missing required (NOT NULL) fields entirely - must not raise; the
        # bad row is logged and safely skipped rather than corrupting the table.
        db.insert_metric({})
        rows = db.fetch_all()
        assert len(rows) == 0

        # A subsequent valid insert should still work fine afterwards.
        db.insert_metric(SAMPLE_RECORD)
        rows = db.fetch_all()
        assert len(rows) == 1
