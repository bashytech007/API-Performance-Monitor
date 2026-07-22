"""
monitor.py
----------
Core monitoring logic: sends HTTP requests to configured API endpoints,
times them, classifies the outcome, and raises console alerts for slow or
failing endpoints. Designed so that a failure in one API can never crash
the monitoring of the others.
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional

import requests

from config import ApiEndpoint, AppConfig
from logger import get_logger
from utils import Colors, format_seconds, utc_timestamp

logger = get_logger(__name__)


@dataclass
class MonitorResult:
    """Structured result of a single API health check."""
    timestamp: str
    api_name: str
    url: str
    response_time: Optional[float]
    status_code: Optional[int]
    success: bool
    error_message: Optional[str] = None

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ApiMonitor:
    """Performs timed HTTP checks against a set of configured API endpoints."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def check_endpoint(self, endpoint: ApiEndpoint) -> MonitorResult:
        """
        Perform a single GET request against `endpoint`, handling every
        category of failure explicitly so the caller always gets back a
        well-formed `MonitorResult` instead of an exception.
        """
        timestamp = utc_timestamp()
        start = time.perf_counter()

        try:
            response = requests.get(endpoint.url, timeout=self.config.timeout_seconds)
            elapsed = time.perf_counter() - start
            success = response.status_code == 200

            result = MonitorResult(
                timestamp=timestamp,
                api_name=endpoint.name,
                url=endpoint.url,
                response_time=round(elapsed, 4),
                status_code=response.status_code,
                success=success,
            )

        except requests.exceptions.Timeout:
            elapsed = time.perf_counter() - start
            result = MonitorResult(
                timestamp=timestamp, api_name=endpoint.name, url=endpoint.url,
                response_time=round(elapsed, 4), status_code=None, success=False,
                error_message="Request timed out",
            )
        except requests.exceptions.ConnectionError:
            result = MonitorResult(
                timestamp=timestamp, api_name=endpoint.name, url=endpoint.url,
                response_time=None, status_code=None, success=False,
                error_message="Connection error (host unreachable / DNS failure)",
            )
        except requests.exceptions.InvalidURL:
            result = MonitorResult(
                timestamp=timestamp, api_name=endpoint.name, url=endpoint.url,
                response_time=None, status_code=None, success=False,
                error_message="Invalid URL",
            )
        except requests.exceptions.HTTPError as exc:
            result = MonitorResult(
                timestamp=timestamp, api_name=endpoint.name, url=endpoint.url,
                response_time=None, status_code=getattr(exc.response, "status_code", None),
                success=False, error_message=f"HTTP error: {exc}",
            )
        except requests.exceptions.RequestException as exc:
            result = MonitorResult(
                timestamp=timestamp, api_name=endpoint.name, url=endpoint.url,
                response_time=None, status_code=None, success=False,
                error_message=f"Request exception: {exc}",
            )
        except Exception as exc:  # noqa: BLE001 - last-resort guard, never let one API crash the run
            logger.exception("Unexpected error while checking '%s'.", endpoint.name)
            result = MonitorResult(
                timestamp=timestamp, api_name=endpoint.name, url=endpoint.url,
                response_time=None, status_code=None, success=False,
                error_message=f"Unexpected error: {exc}",
            )

        self._log_and_alert(result)
        return result

    def check_all(self) -> List[MonitorResult]:
        """
        Check every configured endpoint concurrently using a thread pool.

        Concurrency matters here: with 5+ APIs and network I/O, sequential
        checks would multiply total wall-clock time. A ThreadPoolExecutor
        is appropriate (rather than multiprocessing) because this workload
        is I/O-bound, not CPU-bound.
        """
        results: List[MonitorResult] = []
        with ThreadPoolExecutor(max_workers=self.config.max_worker_threads) as executor:
            futures = {executor.submit(self.check_endpoint, ep): ep for ep in self.config.apis}
            for future in as_completed(futures):
                results.append(future.result())
        # Preserve config order in output for readability/reproducibility
        order = {ep.name: i for i, ep in enumerate(self.config.apis)}
        results.sort(key=lambda r: order.get(r.api_name, 0))
        return results

    def _log_and_alert(self, result: MonitorResult) -> None:
        """Write a structured log entry and print a console alert if thresholds are breached."""
        if result.success:
            logger.info(
                "OK   | %-15s | status=%s | time=%s",
                result.api_name, result.status_code, format_seconds(result.response_time),
            )
        else:
            logger.warning(
                "FAIL | %-15s | status=%s | error=%s",
                result.api_name, result.status_code, result.error_message,
            )

        threshold = self.config.alert_response_time_threshold_seconds
        is_slow = result.response_time is not None and result.response_time > threshold
        is_bad_status = result.status_code is not None and result.status_code != self.config.alert_expected_status_code

        if not result.success or is_slow or is_bad_status:
            self._print_alert(result, is_slow)

    @staticmethod
    def _print_alert(result: MonitorResult, is_slow: bool) -> None:
        """Print a human-readable, color-coded alert box to the console."""
        color = Colors.RED if not result.success else Colors.YELLOW
        reason = result.error_message or ("Slow response" if is_slow else "Unexpected status code")
        print(
            f"{color}{Colors.BOLD}⚠ ALERT{Colors.RESET}\n"
            f"{color}API: {result.api_name}\n"
            f"Status: {result.status_code if result.status_code is not None else 'N/A'}\n"
            f"Response Time: {format_seconds(result.response_time)}\n"
            f"Reason: {reason}{Colors.RESET}\n"
        )
