"""
Structured Logging Configuration

Provides centralized logging with structured output for easier debugging and monitoring.

Author: Cavin Otieno
Email: cavin.otieno012@gmail.com
"""

import logging
import sys
import json
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from pathlib import Path


class StructuredFormatter(logging.Formatter):
    """
    Custom formatter that outputs logs in JSON format for structured logging.

    Each log record is output as a JSON object with standardized fields:
    - timestamp: ISO 8601 formatted timestamp
    - level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    - logger: Logger name
    - message: Log message
    - extra fields: Any additional context
    """

    def format(self, record: logging.LogRecord) -> str:
        """Format the log record as JSON."""
        log_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Add extra fields from the record
        if hasattr(record, "session_id"):
            log_data["session_id"] = record.session_id
        if hasattr(record, "user_id"):
            log_data["user_id"] = record.user_id
        if hasattr(record, "request_id"):
            log_data["request_id"] = record.request_id
        if hasattr(record, "endpoint"):
            log_data["endpoint"] = record.endpoint
        if hasattr(record, "method"):
            log_data["method"] = record.method
        if hasattr(record, "duration_ms"):
            log_data["duration_ms"] = record.duration_ms
        if hasattr(record, "status_code"):
            log_data["status_code"] = record.status_code

        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # Add source location
        log_data["source"] = {
            "file": record.filename,
            "line": record.lineno,
            "function": record.funcName
        }

        return json.dumps(log_data)


class ColoredFormatter(logging.Formatter):
    """
    Colored formatter for console output with ANSI color codes.
    """

    COLORS = {
        "DEBUG": "\033[36m",     # Cyan
        "INFO": "\033[32m",      # Green
        "WARNING": "\033[33m",   # Yellow
        "ERROR": "\033[31m",     # Red
        "CRITICAL": "\033[35m",  # Magenta
        "RESET": "\033[0m"
    }

    def format(self, record: logging.LogRecord) -> str:
        """Format the log record with colors."""
        color = self.COLORS.get(record.levelname, self.COLORS["RESET"])
        reset = self.COLORS["RESET"]

        # Format timestamp
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

        # Build the formatted message
        level = f"{color}{record.levelname:<8}{reset}"
        logger = f"[{record.name}]"
        message = record.getMessage()

        formatted = f"{timestamp} {level} {logger} {message}"

        # Add exception info if present
        if record.exc_info:
            formatted += f"\n{self.formatException(record.exc_info)}"

        return formatted


def setup_logging(
    level: str = "INFO",
    log_file: Optional[str] = None,
    enable_console: bool = True,
    enable_json: bool = False
) -> logging.Logger:
    """
    Set up application logging with structured output.

    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Optional path to log file
        enable_console: Enable console output
        enable_json: Use JSON format for structured logging

    Returns:
        Configured logger instance
    """
    # Create root logger
    logger = logging.getLogger("pybotchi_agent")
    logger.setLevel(getattr(logging, level.upper()))

    # Clear existing handlers
    logger.handlers.clear()

    # Console handler
    if enable_console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, level.upper()))

        if enable_json:
            console_handler.setFormatter(StructuredFormatter())
        else:
            console_handler.setFormatter(ColoredFormatter())

        logger.addHandler(console_handler)

    # File handler
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(getattr(logging, level.upper()))
        file_handler.setFormatter(StructuredFormatter())
        logger.addHandler(file_handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance with the given name.

    Args:
        name: Logger name (typically __name__)

    Returns:
        Logger instance
    """
    return logging.getLogger(f"pybotchi_agent.{name}")


class RequestLogger:
    """
    Context manager for logging HTTP requests with timing information.
    """

    def __init__(
        self,
        logger: logging.Logger,
        endpoint: str,
        method: str,
        session_id: Optional[str] = None
    ):
        self.logger = logger
        self.endpoint = endpoint
        self.method = method
        self.session_id = session_id
        self.start_time = None
        self.status_code = None

    def __enter__(self):
        """Start timing the request."""
        import time
        self.start_time = time.time()

        extra = {
            "endpoint": self.endpoint,
            "method": self.method,
            "event": "request_start"
        }
        if self.session_id:
            extra["session_id"] = self.session_id

        self.logger.info(f"{self.method} {self.endpoint}", extra=extra)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Log request completion with duration."""
        import time

        duration_ms = (time.time() - self.start_time) * 1000

        extra = {
            "endpoint": self.endpoint,
            "method": self.method,
            "duration_ms": round(duration_ms, 2),
            "event": "request_complete"
        }
        if self.session_id:
            extra["session_id"] = self.session_id
        if self.status_code:
            extra["status_code"] = self.status_code
        if exc_type:
            extra["error"] = str(exc_val)
            extra["event"] = "request_error"

        level = logging.ERROR if exc_type else logging.INFO
        self.logger.log(level, f"{self.method} {self.endpoint} - {duration_ms:.2f}ms", extra=extra)

        return False  # Don't suppress exceptions

    def set_status(self, status_code: int):
        """Set the response status code."""
        self.status_code = status_code


# Global logger instance
app_logger = setup_logging(level="INFO")
