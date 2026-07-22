"""
dashboard.py
------------
Generates Matplotlib charts summarizing API monitoring results and saves
them as PNG files under `output/charts/`. Kept separate from `analytics.py`
so that chart *styling* concerns never leak into the numerical analysis
layer (separation of concerns).
"""

from __future__ import annotations

import os
from typing import List

import matplotlib
matplotlib.use("Agg")  # Headless rendering - no display required
import matplotlib.pyplot as plt

from analytics import Analytics, ApiStats
from logger import get_logger

logger = get_logger(__name__)

plt.style.use("seaborn-v0_8-darkgrid" if "seaborn-v0_8-darkgrid" in plt.style.available else "ggplot")


class Dashboard:
    """Renders and saves the full chart suite for a given `Analytics` instance."""

    def __init__(self, analytics: Analytics, charts_folder: str = "output/charts") -> None:
        self.analytics = analytics
        self.charts_folder = charts_folder
        os.makedirs(self.charts_folder, exist_ok=True)

    def generate_all(self) -> List[str]:
        """Generate every chart and return the list of saved file paths."""
        if self.analytics.is_empty:
            logger.warning("No data available - skipping chart generation.")
            return []

        generators = [
            self.response_time_trend_chart,
            self.status_code_distribution_chart,
            self.availability_chart,
            self.error_rate_chart,
            self.success_vs_failure_chart,
            self.avg_response_time_by_api_chart,
        ]
        saved_paths = []
        for generator in generators:
            try:
                path = generator()
                if path:
                    saved_paths.append(path)
            except Exception:
                logger.exception("Failed to generate chart via %s", generator.__name__)
        return saved_paths

    def _save(self, fig: plt.Figure, filename: str) -> str:
        path = os.path.join(self.charts_folder, filename)
        fig.tight_layout()
        fig.savefig(path, dpi=150)
        plt.close(fig)
        logger.info("Saved chart: %s", path)
        return path

    def response_time_trend_chart(self) -> str:
        trend = self.analytics.response_time_trend()
        fig, ax = plt.subplots(figsize=(10, 5))
        for api_name, group in trend.groupby("api_name"):
            ax.plot(group["timestamp"], group["response_time"], marker="o", label=api_name)
        ax.set_title("Response Time Trend")
        ax.set_xlabel("Timestamp")
        ax.set_ylabel("Response Time (seconds)")
        ax.legend(fontsize=8)
        fig.autofmt_xdate(rotation=30)
        return self._save(fig, "response_time_trend.png")

    def status_code_distribution_chart(self) -> str:
        dist = self.analytics.status_code_distribution()
        fig, ax = plt.subplots(figsize=(7, 5))
        dist.plot(kind="bar", ax=ax, color="#4C72B0")
        ax.set_title("Status Code Distribution")
        ax.set_xlabel("Status Code")
        ax.set_ylabel("Count")
        return self._save(fig, "status_code_distribution.png")

    def availability_chart(self) -> str:
        stats = self.analytics.per_api_stats()
        names = [s.api_name for s in stats]
        values = [s.availability_pct for s in stats]
        fig, ax = plt.subplots(figsize=(8, 5))
        ax.bar(names, values, color="#55A868")
        ax.set_title("Availability by API (%)")
        ax.set_ylabel("Availability (%)")
        ax.set_ylim(0, 105)
        plt.setp(ax.get_xticklabels(), rotation=25, ha="right")
        return self._save(fig, "availability.png")

    def error_rate_chart(self) -> str:
        stats = self.analytics.per_api_stats()
        names = [s.api_name for s in stats]
        values = [s.error_rate_pct for s in stats]
        fig, ax = plt.subplots(figsize=(8, 5))
        ax.bar(names, values, color="#C44E52")
        ax.set_title("Error Rate by API (%)")
        ax.set_ylabel("Error Rate (%)")
        plt.setp(ax.get_xticklabels(), rotation=25, ha="right")
        return self._save(fig, "error_rate.png")

    def success_vs_failure_chart(self) -> str:
        overall = self.analytics.overall_stats()
        fig, ax = plt.subplots(figsize=(6, 6))
        labels = ["Successful", "Failed"]
        values = [overall.successful_requests, overall.failed_requests]
        colors = ["#55A868", "#C44E52"]
        if sum(values) == 0:
            values = [1, 0]
        ax.pie(values, labels=labels, autopct="%1.1f%%", colors=colors, startangle=90)
        ax.set_title("Success vs Failure (All APIs)")
        return self._save(fig, "success_vs_failure.png")

    def avg_response_time_by_api_chart(self) -> str:
        stats = self.analytics.per_api_stats()
        names = [s.api_name for s in stats]
        values = [s.avg_response_time or 0 for s in stats]
        fig, ax = plt.subplots(figsize=(8, 5))
        ax.barh(names, values, color="#8172B2")
        ax.set_title("Average Response Time by API")
        ax.set_xlabel("Seconds")
        return self._save(fig, "avg_response_time_by_api.png")
