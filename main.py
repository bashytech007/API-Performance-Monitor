"""
main.py
-------
Entry point for the API Performance Monitoring System.

Orchestrates: configuration loading -> repeated monitoring cycles ->
CSV/SQLite persistence -> analytics -> chart generation -> report export.

Usage:
    python main.py                 # run using config.json settings
    python main.py --cycles 3      # override number of monitoring cycles
    python main.py --interval 10   # override seconds between cycles
"""

from __future__ import annotations

import argparse
import time

from analytics import Analytics
from config import load_config
from csv_logger import CsvLogger
from dashboard import Dashboard
from database import Database
from logger import get_logger, setup_logging
from monitor import ApiMonitor
from report import ReportGenerator
from utils import Colors


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="API Performance Monitoring System")
    parser.add_argument("--cycles", type=int, default=None, help="Number of monitoring cycles to run")
    parser.add_argument("--interval", type=int, default=None, help="Seconds to wait between cycles")
    return parser.parse_args()


def run() -> None:
    args = parse_args()
    config = load_config()
    config.ensure_directories()

    setup_logging(config.log_file)
    logger = get_logger(__name__)

    cycles = args.cycles if args.cycles is not None else config.number_of_cycles
    interval = args.interval if args.interval is not None else config.monitoring_interval_seconds

    print(f"{Colors.BOLD}{Colors.CYAN}API Performance Monitoring System{Colors.RESET}")
    print(f"Monitoring {len(config.apis)} API(s) for {cycles} cycle(s), {interval}s apart.\n")

    monitor = ApiMonitor(config)
    csv_logger = CsvLogger(config.csv_file)
    database = Database(config.sqlite_file)

    logger.info("Starting monitoring run: %d cycle(s), %ds interval.", cycles, interval)

    for cycle in range(1, cycles + 1):
        print(f"{Colors.BOLD}--- Cycle {cycle}/{cycles} ---{Colors.RESET}")
        results = monitor.check_all()

        for result in results:
            record = result.as_dict()
            csv_logger.append(record)
            database.insert_metric(record)

        if cycle < cycles:
            time.sleep(interval)

    logger.info("Monitoring run complete. Generating analytics, charts, and reports.")

    # Analyze everything ever recorded in the database (not just this run)
    all_records = database.fetch_all()
    analytics = Analytics(all_records)

    if analytics.is_empty:
        print("No data collected - skipping analytics, charts, and report generation.")
        return

    overall_stats = analytics.overall_stats()
    per_api_stats = analytics.per_api_stats()

    print(f"\n{Colors.BOLD}{Colors.GREEN}Summary{Colors.RESET}")
    print(f"  Total requests:   {overall_stats.total_requests}")
    print(f"  Availability:     {overall_stats.availability_pct}%")
    print(f"  Avg response:     {overall_stats.avg_response_time}s")
    print(f"  Error rate:       {overall_stats.error_rate_pct}%")

    dashboard = Dashboard(analytics, config.charts_folder)
    chart_paths = dashboard.generate_all()
    print(f"\nGenerated {len(chart_paths)} chart(s) in '{config.charts_folder}/'.")

    report = ReportGenerator(overall_stats, per_api_stats)
    report.save(config.report_txt_file, config.report_html_file)
    print(f"Report saved to '{config.report_txt_file}' and '{config.report_html_file}'.")


if __name__ == "__main__":
    run()
