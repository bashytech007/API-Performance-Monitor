"""Unit tests for monitor.py - request timing and error-handling paths."""

import os
import sys
from unittest.mock import patch, MagicMock

import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import ApiEndpoint, AppConfig
from monitor import ApiMonitor


def make_config() -> AppConfig:
    return AppConfig(apis=[ApiEndpoint(name="Test API", url="https://example.com")])


class TestApiMonitor:
    @patch("monitor.requests.get")
    def test_successful_request_returns_success_result(self, mock_get):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_get.return_value = mock_response

        monitor = ApiMonitor(make_config())
        result = monitor.check_endpoint(ApiEndpoint(name="Test API", url="https://example.com"))

        assert result.success is True
        assert result.status_code == 200
        assert result.response_time is not None
        assert result.error_message is None

    @patch("monitor.requests.get")
    def test_non_200_status_marks_failure(self, mock_get):
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_get.return_value = mock_response

        monitor = ApiMonitor(make_config())
        result = monitor.check_endpoint(ApiEndpoint(name="Test API", url="https://example.com"))

        assert result.success is False
        assert result.status_code == 500

    @patch("monitor.requests.get", side_effect=requests.exceptions.Timeout())
    def test_timeout_is_handled_gracefully(self, mock_get):
        monitor = ApiMonitor(make_config())
        result = monitor.check_endpoint(ApiEndpoint(name="Test API", url="https://example.com"))

        assert result.success is False
        assert result.error_message == "Request timed out"

    @patch("monitor.requests.get", side_effect=requests.exceptions.ConnectionError())
    def test_connection_error_is_handled_gracefully(self, mock_get):
        monitor = ApiMonitor(make_config())
        result = monitor.check_endpoint(ApiEndpoint(name="Test API", url="https://example.com"))

        assert result.success is False
        assert "Connection error" in result.error_message

    @patch("monitor.requests.get", side_effect=ValueError("boom"))
    def test_unexpected_exception_never_crashes(self, mock_get):
        """A completely unexpected exception should still yield a MonitorResult, not raise."""
        monitor = ApiMonitor(make_config())
        result = monitor.check_endpoint(ApiEndpoint(name="Test API", url="https://example.com"))

        assert result.success is False
        assert "Unexpected error" in result.error_message

    @patch("monitor.requests.get")
    def test_check_all_never_raises_when_one_api_fails(self, mock_get):
        """Multiple APIs, one throws - check_all() should still return results for all of them."""
        def side_effect(url, timeout):
            if "fail" in url:
                raise requests.exceptions.ConnectionError()
            resp = MagicMock()
            resp.status_code = 200
            return resp

        mock_get.side_effect = side_effect
        config = AppConfig(apis=[
            ApiEndpoint(name="Good API", url="https://good.example.com"),
            ApiEndpoint(name="Bad API", url="https://fail.example.com"),
        ])
        monitor = ApiMonitor(config)
        results = monitor.check_all()

        assert len(results) == 2
        outcomes = {r.api_name: r.success for r in results}
        assert outcomes["Good API"] is True
        assert outcomes["Bad API"] is False
