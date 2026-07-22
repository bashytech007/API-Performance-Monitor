"""Unit tests for analytics.py - response time, availability, and error-rate calculations."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analytics import Analytics


SAMPLE_RECORDS = [
    {"timestamp": "2026-01-01T00:00:00Z", "api_name": "API A", "url": "http://a", "response_time": 0.5, "status_code": 200, "success": True},
    {"timestamp": "2026-01-01T00:00:10Z", "api_name": "API A", "url": "http://a", "response_time": 1.5, "status_code": 200, "success": True},
    {"timestamp": "2026-01-01T00:00:20Z", "api_name": "API A", "url": "http://a", "response_time": None, "status_code": 500, "success": False},
    {"timestamp": "2026-01-01T00:00:00Z", "api_name": "API B", "url": "http://b", "response_time": 2.0, "status_code": 200, "success": True},
]


class TestAvailabilityAndErrorRate:
    def test_overall_availability(self):
        analytics = Analytics(SAMPLE_RECORDS)
        stats = analytics.overall_stats()
        assert stats.total_requests == 4
        assert stats.successful_requests == 3
        assert stats.failed_requests == 1
        assert stats.availability_pct == 75.0

    def test_overall_error_rate(self):
        analytics = Analytics(SAMPLE_RECORDS)
        stats = analytics.overall_stats()
        assert stats.error_rate_pct == 25.0

    def test_per_api_availability(self):
        analytics = Analytics(SAMPLE_RECORDS)
        per_api = {s.api_name: s for s in analytics.per_api_stats()}
        assert per_api["API A"].availability_pct == round(2 / 3 * 100, 2)
        assert per_api["API B"].availability_pct == 100.0

    def test_empty_records_return_none(self):
        analytics = Analytics([])
        assert analytics.is_empty
        assert analytics.overall_stats() is None
        assert analytics.per_api_stats() == []


class TestResponseTimeCalculations:
    def test_avg_min_max_median(self):
        analytics = Analytics(SAMPLE_RECORDS)
        per_api = {s.api_name: s for s in analytics.per_api_stats()}
        api_a = per_api["API A"]
        # Only the two successful requests (0.5, 1.5) have a response_time
        assert api_a.avg_response_time == 1.0
        assert api_a.min_response_time == 0.5
        assert api_a.max_response_time == 1.5
        assert api_a.median_response_time == 1.0

    def test_single_data_point_has_no_std_dev(self):
        analytics = Analytics(SAMPLE_RECORDS)
        per_api = {s.api_name: s for s in analytics.per_api_stats()}
        # API B has only a single response time reading
        assert per_api["API B"].std_dev_response_time is None

    def test_missing_response_times_excluded_from_stats(self):
        analytics = Analytics(SAMPLE_RECORDS)
        per_api = {s.api_name: s for s in analytics.per_api_stats()}
        # API A has 3 requests but only 2 have a response_time
        assert per_api["API A"].total_requests == 3
