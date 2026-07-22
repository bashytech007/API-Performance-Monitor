"""
report.py
---------
Generates a professional, human-readable performance report (both plain
TXT and styled HTML) from the aggregate statistics produced by
`analytics.py`. This is the artifact a stakeholder or hiring manager would
actually read, so wording and structure matter as much as the numbers.
"""

from __future__ import annotations

import datetime as dt
import os
from typing import List, Optional

from analytics import ApiStats
from logger import get_logger
from utils import format_percentage, format_seconds

logger = get_logger(__name__)


class ReportGenerator:
    """Builds an Executive-Summary-style report from computed statistics."""

    def __init__(self, overall: Optional[ApiStats], per_api: List[ApiStats]) -> None:
        self.overall = overall
        self.per_api = per_api
        self.generated_at = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    # ------------------------------------------------------------------ #
    # Shared content-building helpers
    # ------------------------------------------------------------------ #

    def _recommendations(self) -> List[str]:
        recs = []
        if not self.overall or self.overall.total_requests == 0:
            return ["No monitoring data was collected yet; run the monitor before drawing conclusions."]

        for api in self.per_api:
            if api.availability_pct < 99.0:
                recs.append(
                    f"'{api.api_name}' availability is {format_percentage(api.availability_pct)}, "
                    "below the 99% target. Investigate recent failures and consider a retry/circuit-breaker policy."
                )
            if api.avg_response_time and api.avg_response_time > 1.0:
                recs.append(
                    f"'{api.api_name}' average response time is {format_seconds(api.avg_response_time)}, "
                    "exceeding the 1-second alert threshold. Consider caching, CDN placement, or backend profiling."
                )
            if api.std_dev_response_time and api.avg_response_time and api.std_dev_response_time > api.avg_response_time:
                recs.append(
                    f"'{api.api_name}' response times are highly variable (std dev exceeds the mean). "
                    "This inconsistency can be worse for user experience than a uniformly slow API."
                )

        if not recs:
            recs.append("All monitored APIs are meeting availability and performance targets. Continue routine monitoring.")
        return recs

    def _executive_summary(self) -> str:
        if not self.overall or self.overall.total_requests == 0:
            return "No requests were recorded during this monitoring period."
        return (
            f"Across {self.overall.total_requests} total requests to {len(self.per_api)} monitored API(s), "
            f"overall availability was {format_percentage(self.overall.availability_pct)} with an average "
            f"response time of {format_seconds(self.overall.avg_response_time)}. "
            f"{self.overall.failed_requests} request(s) failed, for an error rate of "
            f"{format_percentage(self.overall.error_rate_pct)}."
        )

    # ------------------------------------------------------------------ #
    # TXT report
    # ------------------------------------------------------------------ #

    def to_txt(self) -> str:
        lines = []
        lines.append("=" * 70)
        lines.append("API PERFORMANCE MONITORING REPORT".center(70))
        lines.append("=" * 70)
        lines.append(f"Generated: {self.generated_at}")
        lines.append("")
        lines.append("EXECUTIVE SUMMARY")
        lines.append("-" * 70)
        lines.append(self._executive_summary())
        lines.append("")

        if self.overall:
            lines.append("MONITORING STATISTICS (ALL APIs)")
            lines.append("-" * 70)
            lines.extend(self._stat_block_lines(self.overall))
            lines.append("")

        lines.append("AVAILABILITY & RESPONSE TIME ANALYSIS (PER API)")
        lines.append("-" * 70)
        for api in self.per_api:
            lines.append(f"[{api.api_name}]")
            lines.extend(self._stat_block_lines(api, indent="    "))
            lines.append("")

        lines.append("ERROR ANALYSIS")
        lines.append("-" * 70)
        for api in self.per_api:
            lines.append(f"  {api.api_name}: {api.failed_requests} failed / {api.total_requests} total "
                          f"({format_percentage(api.error_rate_pct)} error rate)")
        lines.append("")

        lines.append("RECOMMENDATIONS")
        lines.append("-" * 70)
        for i, rec in enumerate(self._recommendations(), start=1):
            lines.append(f"  {i}. {rec}")
        lines.append("")

        lines.append("CONCLUSION")
        lines.append("-" * 70)
        lines.append(
            "This report was generated automatically by the API Performance Monitoring "
            "System. Regular monitoring is recommended to detect regressions before they "
            "affect end users."
        )
        lines.append("=" * 70)
        return "\n".join(lines)

    @staticmethod
    def _stat_block_lines(stats: ApiStats, indent: str = "") -> List[str]:
        return [
            f"{indent}Total Requests:        {stats.total_requests}",
            f"{indent}Successful Requests:   {stats.successful_requests}",
            f"{indent}Failed Requests:       {stats.failed_requests}",
            f"{indent}Availability:          {format_percentage(stats.availability_pct)}",
            f"{indent}Error Rate:            {format_percentage(stats.error_rate_pct)}",
            f"{indent}Avg Response Time:     {format_seconds(stats.avg_response_time)}",
            f"{indent}Min Response Time:     {format_seconds(stats.min_response_time)}",
            f"{indent}Max Response Time:     {format_seconds(stats.max_response_time)}",
            f"{indent}Median Response Time:  {format_seconds(stats.median_response_time)}",
            f"{indent}Std Dev Response Time: {format_seconds(stats.std_dev_response_time)}",
            f"{indent}Requests / Second:     {stats.requests_per_second if stats.requests_per_second else 'N/A'}",
        ]

    # ------------------------------------------------------------------ #
    # HTML report
    # ------------------------------------------------------------------ #

    def to_html(self) -> str:
        rows = ""
        for api in self.per_api:
            rows += f"""
            <tr>
                <td>{api.api_name}</td>
                <td>{api.total_requests}</td>
                <td>{format_percentage(api.availability_pct)}</td>
                <td>{format_percentage(api.error_rate_pct)}</td>
                <td>{format_seconds(api.avg_response_time)}</td>
                <td>{format_seconds(api.min_response_time)}</td>
                <td>{format_seconds(api.max_response_time)}</td>
                <td>{format_seconds(api.median_response_time)}</td>
                <td>{format_seconds(api.std_dev_response_time)}</td>
            </tr>"""

        recs_html = "".join(f"<li>{r}</li>" for r in self._recommendations())

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>API Performance Monitoring Report</title>
<style>
    body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 40px; color: #222; background: #f7f8fa; }}
    h1 {{ color: #1a1a2e; }}
    h2 {{ color: #16213e; border-bottom: 2px solid #e1e1e8; padding-bottom: 6px; margin-top: 40px; }}
    .meta {{ color: #666; font-size: 0.9em; }}
    .summary-box {{ background: #eef2ff; border-left: 4px solid #4C72B0; padding: 16px 20px; border-radius: 4px; }}
    table {{ border-collapse: collapse; width: 100%; margin-top: 12px; background: white; }}
    th, td {{ border: 1px solid #ddd; padding: 8px 12px; text-align: left; font-size: 0.92em; }}
    th {{ background: #1a1a2e; color: white; }}
    tr:nth-child(even) {{ background: #f2f2f7; }}
    ul {{ line-height: 1.8; }}
    .footer {{ margin-top: 40px; font-size: 0.85em; color: #888; }}
</style>
</head>
<body>
    <h1>API Performance Monitoring Report</h1>
    <p class="meta">Generated: {self.generated_at}</p>

    <h2>Executive Summary</h2>
    <div class="summary-box">{self._executive_summary()}</div>

    <h2>Performance by API</h2>
    <table>
        <tr>
            <th>API</th><th>Total</th><th>Availability</th><th>Error Rate</th>
            <th>Avg RT</th><th>Min RT</th><th>Max RT</th><th>Median RT</th><th>Std Dev</th>
        </tr>
        {rows}
    </table>

    <h2>Recommendations</h2>
    <ul>{recs_html}</ul>

    <h2>Conclusion</h2>
    <p>This report was generated automatically by the API Performance Monitoring System.
    Regular monitoring is recommended to detect regressions before they affect end users.</p>

    <div class="footer">API Performance Monitoring System &mdash; Automated Report</div>
</body>
</html>"""

    def save(self, txt_path: str, html_path: str) -> None:
        """Write both report formats to disk, creating parent folders as needed."""
        for path, content in ((txt_path, self.to_txt()), (html_path, self.to_html())):
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            logger.info("Saved report: %s", path)
