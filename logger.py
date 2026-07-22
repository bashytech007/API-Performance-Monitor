"""
logger.py
---------
Centralized logging configuration for the API Performance Monitoring System.

All modules should call `get_logger(__name__)` rather than instantiating
their own handlers, so log formatting and destinations stay consistent
across the whole application.
"""

from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler


_CONFIGURED = False


def setup_logging(log_file: str = "logs/api_monitor.log", level: int = logging.INFO) -> None:
    """
    Configure the root logger once for the entire application.

    Adds two handlers:
      1. A rotating file handler (5 MB per file, 3 backups) writing to `log_file`.
      2. A console (stream) handler for real-time visibility during monitoring.
    """
    global _CONFIGURED
    if _CONFIGURED:
        return

    os.makedirs(os.path.dirname(log_file) or ".", exist_ok=True)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = RotatingFileHandler(log_file, maxBytes=5 * 1024 * 1024, backupCount=3)
    file_handler.setFormatter(formatter)
    file_handler.setLevel(level)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(level)

    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """Return a module-level logger. Call `setup_logging()` before first use."""
    return logging.getLogger(name)
