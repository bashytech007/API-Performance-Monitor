"""
analytics.py
------------
Data analysis layer built on Pandas. Converts raw request-level records
(from CSV or SQLite) into aggregate performance metrics used by the
dashboard and the report generator.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import pandas as pd

from logger import get_logger
from utils import safe_divide

logger = get_logger(__name__)


@dataclass
class ApiStats:
    """Aggregate performance statistics for a single monitored API."""
    api_name: str
    total_requests: int
    successful_requests: int
    failed_requests: int
    availability_pct: float
    error_rate_pct: float
    avg_response_time: Optional[float]
    min_response_time: Optional[float]
    max_response_time: Optional[float]
    median_response_time: Optional[float]
    std_dev_response_time: Optional[float]
    requests_per_second: Optional[float]


class Analytics:
    """Computes performance metrics from a DataFrame of raw monitoring records."""

    REQUIRED_COLUMNS = {"timestamp", "api_name", "url", "response_time", "status_code", "success"}

    def __init__(self, records: List[Dict[str, Any]]) -> None:
        self.df = pd.DataFrame(records)
        if not self.df.empty:
            missing = self.REQUIRED_COLUMNS - set(self.df.columns)
            if missing:
                raise ValueError(f"Records are missing required columns: {missing}")
            self.df["timestamp"] = pd.to_datetime(self.df["timestamp"], errors="coerce")
            self.df["success"] = self.df["success"].astype(bool)

    @property
    def is_empty(self) -> bool:
        return self.df.empty

    def overall_stats(self) -> Optional[ApiStats]:
        """Compute stats across every API combined."""
        if self.is_empty:
            return None
        return self._compute_stats(self.df, "ALL APIs")

    def per_api_stats(self) -> List[ApiStats]:
        """Compute stats broken down per individual API."""
        if self.is_empty:
            return []
        stats = []
        for api_name, group in self.df.groupby("api_name"):
            stats.append(self._compute_stats(group, api_name))
        return stats

    def _compute_stats(self, df: pd.DataFrame, label: str) -> ApiStats:
        total = len(df)
        successful = int(df["success"].sum())
        failed = total - successful

        response_times = df.loc[df["response_time"].notna(), "response_time"]

        duration_seconds = None
        if total > 1:
            span = (df["timestamp"].max() - df["timestamp"].min()).total_seconds()
            duration_seconds = span if span > 0 else None

        return ApiStats(
            api_name=label,
            total_requests=total,
            successful_requests=successful,
            failed_requests=failed,
            availability_pct=round(safe_divide(successful, total) * 100, 2),
            error_rate_pct=round(safe_divide(failed, total) * 100, 2),
            avg_response_time=round(response_times.mean(), 4) if not response_times.empty else None,
            min_response_time=round(response_times.min(), 4) if not response_times.empty else None,
            max_response_time=round(response_times.max(), 4) if not response_times.empty else None,
            median_response_time=round(response_times.median(), 4) if not response_times.empty else None,
            std_dev_response_time=round(response_times.std(), 4) if len(response_times) > 1 else None,
            requests_per_second=round(safe_divide(total, duration_seconds), 4) if duration_seconds else None,
        )

    def status_code_distribution(self) -> pd.Series:
        """Return counts of each HTTP status code seen (including missing/None as 'N/A')."""
        if self.is_empty:
            return pd.Series(dtype=int)
        return self.df["status_code"].fillna("N/A").value_counts()

    def response_time_trend(self) -> pd.DataFrame:
        """Return timestamp/response_time/api_name columns sorted for trend plotting."""
        if self.is_empty:
            return pd.DataFrame(columns=["timestamp", "response_time", "api_name"])
        return self.df[["timestamp", "response_time", "api_name"]].sort_values("timestamp")
