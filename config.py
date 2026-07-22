

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List


CONFIG_FILE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

_DEFAULT_CONFIG: Dict[str, Any] = {
    "apis": [
        {"name": "Posts API", "url": "https://jsonplaceholder.typicode.com/posts"},
    ],
    "timeout_seconds": 5,
    "monitoring_interval_seconds": 30,
    "number_of_cycles": 1,
    "alert_response_time_threshold_seconds": 1.0,
    "alert_expected_status_code": 200,
    "max_worker_threads": 5,
    "output": {
        "data_folder": "data",
        "logs_folder": "logs",
        "output_folder": "output",
        "charts_folder": "output/charts",
        "csv_file": "data/api_metrics.csv",
        "sqlite_file": "data/api_monitor.db",
        "log_file": "logs/api_monitor.log",
        "report_txt_file": "output/report.txt",
        "report_html_file": "output/report.html",
    },
}


@dataclass
class ApiEndpoint:
    """Represents a single monitored API endpoint."""
    name: str
    url: str


@dataclass
class AppConfig:
    """
    Strongly-typed application configuration object.

    Using a dataclass (instead of passing raw dictionaries around) gives us
    IDE autocompletion, type checking, and a single source of truth for what
    configuration values the application expects.
    """
    apis: List[ApiEndpoint] = field(default_factory=list)
    timeout_seconds: float = 5.0
    monitoring_interval_seconds: int = 30
    number_of_cycles: int = 1
    alert_response_time_threshold_seconds: float = 1.0
    alert_expected_status_code: int = 200
    max_worker_threads: int = 5

    data_folder: str = "data"
    logs_folder: str = "logs"
    output_folder: str = "output"
    charts_folder: str = "output/charts"
    csv_file: str = "data/api_metrics.csv"
    sqlite_file: str = "data/api_monitor.db"
    log_file: str = "logs/api_monitor.log"
    report_txt_file: str = "output/report.txt"
    report_html_file: str = "output/report.html"

    def ensure_directories(self) -> None:
        """Create every output directory declared in the config if missing."""
        for folder in (self.data_folder, self.logs_folder, self.output_folder, self.charts_folder):
            os.makedirs(folder, exist_ok=True)


def _merge_with_defaults(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Fill in any missing keys in `raw` using `_DEFAULT_CONFIG`."""
    merged = dict(_DEFAULT_CONFIG)
    merged.update({k: v for k, v in raw.items() if k != "output"})
    merged_output = dict(_DEFAULT_CONFIG["output"])
    merged_output.update(raw.get("output", {}))
    merged["output"] = merged_output
    return merged


def load_config(path: str = CONFIG_FILE_PATH) -> AppConfig:
    """
    Load configuration from a JSON file into an `AppConfig` instance.

    Falls back to defaults (and logs a warning to stderr, since the logger
    itself depends on this config) if the file is missing or invalid JSON.
    """
    raw: Dict[str, Any]
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"[config] WARNING: could not load '{path}' ({exc}); using defaults.")
        raw = {}

    merged = _merge_with_defaults(raw)
    output = merged["output"]

    return AppConfig(
        apis=[ApiEndpoint(name=item["name"], url=item["url"]) for item in merged["apis"]],
        timeout_seconds=float(merged["timeout_seconds"]),
        monitoring_interval_seconds=int(merged["monitoring_interval_seconds"]),
        number_of_cycles=int(merged.get("number_of_cycles", 1)),
        alert_response_time_threshold_seconds=float(merged["alert_response_time_threshold_seconds"]),
        alert_expected_status_code=int(merged["alert_expected_status_code"]),
        max_worker_threads=int(merged["max_worker_threads"]),
        data_folder=output["data_folder"],
        logs_folder=output["logs_folder"],
        output_folder=output["output_folder"],
        charts_folder=output["charts_folder"],
        csv_file=output["csv_file"],
        sqlite_file=output["sqlite_file"],
        log_file=output["log_file"],
        report_txt_file=output["report_txt_file"],
        report_html_file=output["report_html_file"],
    )
