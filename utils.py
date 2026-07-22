"""
utils.py
--------
Small, reusable, dependency-light helper functions shared across the
project. Keeping these separate avoids duplicating logic in `monitor.py`,
`analytics.py`, and `report.py`.
"""

from __future__ import annotations

import datetime as _dt
from typing import Optional


def utc_timestamp() -> str:
    """Return the current UTC time as an ISO-8601 string (second precision)."""
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def format_seconds(value: Optional[float], decimals: int = 3) -> str:
    """Format a float number of seconds for human-readable display, e.g. '0.842s'."""
    if value is None:
        return "N/A"
    return f"{value:.{decimals}f}s"


def format_percentage(value: Optional[float], decimals: int = 2) -> str:
    """Format a float ratio (0-100 scale) as a percentage string, e.g. '99.80%'."""
    if value is None:
        return "N/A"
    return f"{value:.{decimals}f}%"


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Divide two numbers, returning `default` instead of raising on division by zero."""
    if denominator == 0:
        return default
    return numerator / denominator


class Colors:
    """ANSI color codes for readable console alerts (degrades gracefully if unsupported)."""
    RED = "\033[91m"
    YELLOW = "\033[93m"
    GREEN = "\033[92m"
    CYAN = "\033[96m"
    BOLD = "\033[1m"
    RESET = "\033[0m"
