# API Performance Monitor

A modular, production-style Python application that continuously monitors REST APIs, measures their performance, stores results in CSV and SQLite, analyzes historical data with Pandas, generates Matplotlib dashboards, and produces professional TXT/HTML reports with automated recommendations.

Built as a portfolio-ready case study demonstrating OOP design, error handling, data analysis, and clean software architecture in Python.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Objectives](#objectives)
- [Features](#features)
- [Technologies](#technologies)
- [Folder Structure](#folder-structure)
- [Installation](#installation)
- [Usage](#usage)
- [Configuration](#configuration)
- [Sample Output](#sample-output)
- [Testing](#testing)
- [Challenges & Solutions](#challenges--solutions)
- [Lessons Learned](#lessons-learned)
- [Future Improvements](#future-improvements)

---

## Project Overview

`API Performance Monitor` sends timed HTTP requests to a configurable list of REST APIs on a repeating schedule, records the outcome of every request, and turns that raw data into actionable insight: availability percentages, error rates, response-time statistics, visual dashboards, and a written report with concrete recommendations.

It is built the way a small internal SRE tool would be built at a real company: modular files with single responsibilities, a JSON configuration file instead of hard-coded values, structured logging, two storage backends, and a unit test suite.

## Objectives

- Demonstrate professional Python engineering practices (PEP 8, type hints, docstrings, SOLID-ish separation of concerns).
- Consume real REST APIs and handle every realistic failure mode without crashing.
- Turn raw monitoring data into meaningful metrics using Pandas.
- Visualize performance using Matplotlib.
- Package the result as a clean, testable, GitHub-ready portfolio project.

## Features

- **Concurrent monitoring** of multiple APIs via `ThreadPoolExecutor` (I/O-bound workload → threads, not processes).
- **Full metric suite**: total/successful/failed requests, availability %, error rate %, average/min/max/median response time, standard deviation, and requests-per-second throughput.
- **Dual storage**: every request is written to both a CSV file and a SQLite database (auto-created on first run).
- **Robust error handling**: timeouts, connection errors, invalid URLs, HTTP errors, and any unexpected exception are all caught explicitly — one failing API never stops the others or crashes the program.
- **Console + file alerting**: a colored `⚠ ALERT` box is printed whenever response time exceeds the configured threshold or a non-200 status is returned, in addition to structured log entries.
- **Six-chart dashboard**: response-time trend, status-code distribution, availability by API, error rate by API, success-vs-failure pie chart, and average response time by API — all saved as PNGs.
- **Automated reporting**: an Executive Summary, per-API statistics, error analysis, and rule-based recommendations, exported as both `.txt` and styled `.html`.
- **Everything is configurable** through `config.json` — API list, timeout, monitoring interval, number of cycles, alert thresholds, thread pool size, and every output path.
- **18 unit tests** covering response-time math, availability/error-rate calculations, CSV round-tripping, SQLite insertion, and every monitor error path (via mocked `requests` calls).

## Technologies

| Category | Tool |
|---|---|
| Language | Python 3.10+ |
| HTTP client | `requests` |
| Data analysis | `pandas` |
| Visualization | `matplotlib` |
| Storage | `csv` (stdlib), `sqlite3` (stdlib) |
| Concurrency | `concurrent.futures.ThreadPoolExecutor` |
| Testing | `pytest` |
| Logging | `logging` (rotating file handler + console) |

## Folder Structure

```
API-Performance-Monitor/
├── config.json              # All configurable values (APIs, thresholds, paths)
├── config.py                # Typed config loader (AppConfig dataclass)
├── logger.py                # Centralized logging setup
├── utils.py                 # Shared helpers (timestamps, formatting, ANSI colors)
├── monitor.py                # Core HTTP monitoring + error handling + alerts
├── csv_logger.py             # CSV storage backend
├── database.py               # SQLite storage backend (auto-creates schema)
├── analytics.py               # Pandas-based metric calculations
├── dashboard.py               # Matplotlib chart generation
├── report.py                  # TXT / HTML report generation
├── main.py                    # Orchestrates the full pipeline (entry point)
├── requirements.txt
├── .gitignore
├── LICENSE
├── README.md
├── data/                       # api_metrics.csv, api_monitor.db 
├── logs/                       # api_monitor.log (generated)
├── output/
│   ├── report.txt              # Generated report (plain text)
│   ├── report.html             # Generated report (styled HTML)
│   └── charts/                 # 6 generated PNG charts
├── screenshots/                 # Sample chart images for this README
└── tests/
    ├── test_monitor.py          # Error-handling & timing tests (mocked requests)
    ├── test_analytics.py        # Availability / error-rate / response-time math
    └── test_storage.py          # CSV logging + SQLite insertion tests
```

## Installation

```bash
git clone https://github.com/bashytech007/API-Performance-Monitor.git
cd API-Performance-Monitor
python -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

Run a full monitoring session using the settings in `config.json`:

```bash
python main.py
```

Override the number of cycles or the interval between them without editing the config file:

```bash
python main.py --cycles 10 --interval 15
```

Each run will:
1. Ping every configured API `--cycles` times, `--interval` seconds apart.
2. Print live console alerts for slow responses or bad status codes.
3. Log every request to `data/api_metrics.csv` and `data/api_monitor.db`.
4. Write structured logs to `logs/api_monitor.log`.
5. Analyze **all** historical data (not just this run) with Pandas.
6. Save 6 charts to `output/charts/`.
7. Generate `output/report.txt` and `output/report.html`.

## Configuration

Everything lives in `config.json` — nothing is hard-coded in the source:

```json
{
  "apis": [
    { "name": "Posts API", "url": "https://jsonplaceholder.typicode.com/posts" }
  ],
  "timeout_seconds": 5,
  "monitoring_interval_seconds": 30,
  "number_of_cycles": 5,
  "alert_response_time_threshold_seconds": 1.0,
  "alert_expected_status_code": 200,
  "max_worker_threads": 5,
  "output": {
    "csv_file": "data/api_metrics.csv",
    "sqlite_file": "data/api_monitor.db",
    "log_file": "logs/api_monitor.log",
    "report_txt_file": "output/report.txt",
    "report_html_file": "output/report.html",
    "charts_folder": "output/charts"
  }
}
```

> **Note on default APIs:** the default `config.json` targets `jsonplaceholder.typicode.com` and `dummyjson.com`, both of which are free, public, unauthenticated APIs suited to this project. Swap in any REST API — internal or external — by editing the `apis` list.

## Sample Output

The charts below were generated by an actual run of `main.py` against live APIs during development (see [Challenges & Solutions](#challenges--solutions) for why the sandboxed dev environment's demo run targeted `api.github.com` endpoints instead of the default list — the code path is identical either way).

**Response Time Trend** — tracks every request over time, one line per API:

![Response Time Trend](screenshots/response_time_trend.png)

**Success vs. Failure** — quick at-a-glance health check across all monitored APIs:

![Success vs Failure](screenshots/success_vs_failure.png)

**Availability by API**, **Error Rate by API**, **Status Code Distribution**, and **Average Response Time by API** charts are also generated on every run and saved to `output/charts/`.

Sample console alert:

```
 ALERT
API: GitHub Invalid Endpoint
Status: 403
Response Time: 0.239s
Reason: Unexpected status code
```

Sample report excerpt (`output/report.txt`):

```
EXECUTIVE SUMMARY
----------------------------------------------------------------------
Across 20 total requests to 5 monitored API(s), overall availability was
35.00% with an average response time of 0.284s. 13 request(s) failed, for
an error rate of 65.00%.

RECOMMENDATIONS
----------------------------------------------------------------------
  1. 'GitHub Zen' availability is 0.00%, below the 99% target. Investigate
     recent failures and consider a retry/circuit-breaker policy.
```

## Testing

Run the full test suite:

```bash
pytest tests/ -v
```

18 tests cover:
- **`test_analytics.py`** — availability %, error rate %, average/min/max/median response time, std-dev edge cases, and empty-dataset handling.
- **`test_monitor.py`** — successful requests, non-200 statuses, timeouts, connection errors, and a fully unexpected exception, all via mocked `requests.get` calls so no real network access is needed to test error handling.
- **`test_storage.py`** — CSV header-writing/round-tripping and SQLite schema creation/insertion, including a malformed record that must be safely skipped rather than crashing the app.

## Challenges & Solutions

| Challenge | Solution |
|---|---|
| One failing API must never crash monitoring of the others | Every `requests` exception category (`Timeout`, `ConnectionError`, `InvalidURL`, `HTTPError`, generic `RequestException`) is caught individually, plus a final broad `except Exception` safety net, each converted into a well-formed `MonitorResult` rather than propagated. |
| Sequential monitoring of 5+ APIs multiplies wall-clock time | Used `ThreadPoolExecutor` since the workload is I/O-bound (waiting on network), not CPU-bound — threads, not processes or `asyncio`, gave the simplest correct concurrency model for this scale. |
| Config values scattered across modules become hard to change safely | Centralized everything into `config.json`, loaded once into a typed `AppConfig` dataclass with default fallbacks, so no module ever reads the file directly. |
| Dev/sandbox network restrictions blocked outbound calls to `jsonplaceholder.typicode.com` / `dummyjson.com` during testing | The application code is endpoint-agnostic — it doesn't matter which URLs are in `config.json`. Sample output in this README was generated against `api.github.com` endpoints (reachable in the dev sandbox) purely to produce real, non-fabricated charts and reports; end users running this on a normal machine can use the default config unmodified. |
| Needed both a durable audit log (CSV) and a queryable store (SQLite) without duplicating logic | Kept them as two independent, single-responsibility modules (`csv_logger.py`, `database.py`) that both accept the same record shape from `monitor.py`, so either can be swapped or dropped independently. |

## Lessons Learned

- Separating **data collection** (`monitor.py`), **persistence** (`csv_logger.py` / `database.py`), **analysis** (`analytics.py`), **visualization** (`dashboard.py`), and **reporting** (`report.py`) made every module independently testable — the entire analytics and reporting layer has full test coverage without a single real network call.
- Mocking `requests.get` (rather than hitting real APIs in tests) makes the test suite fast, deterministic, and runnable in any CI environment regardless of network policy.
- A typed configuration dataclass catches typos and missing keys immediately at startup instead of surfacing as confusing `KeyError`s deep inside business logic.

## Future Improvements

- Add a Streamlit or Plotly interactive dashboard as an alternative to static Matplotlib charts.
- Add email / Slack / Discord webhook notifications for alerts, gated behind the existing threshold logic in `monitor.py`.
- Containerize with Docker and add a GitHub Actions workflow to run `pytest` on every push.
- Support async monitoring (`httpx` + `asyncio`) as an alternative backend for very large API lists.
- Add historical trend comparison (e.g., "availability dropped 5% vs. last week") to the report's recommendations engine.

---

## License

Released under the [MIT License](LICENSE).
