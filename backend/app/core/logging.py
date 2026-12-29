"""Structured logging setup for PRE-SHIELD."""

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any
from backend.app.core.config import get_settings


class StructuredJsonFormatter(logging.Formatter):
    """Formats log records into standard JSON with structured fields."""

    def __init__(self, service_name: str) -> None:
        super().__init__()
        self.service_name = service_name

    def format(self, record: logging.LogRecord) -> str:
        log_payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "service": self.service_name,
            "message": record.getMessage(),
        }

        # Include exception trace if present
        if record.exc_info:
            log_payload["exception"] = self.formatException(record.exc_info)

        # Include any custom extra attributes passed to logger
        for key, val in record.__dict__.items():
            if key not in {
                "name", "msg", "args", "levelname", "levelno", "pathname", "filename",
                "module", "exc_info", "exc_text", "stack_info", "lineno", "funcName",
                "created", "msecs", "relativeCreated", "thread", "threadName",
                "processName", "process", "message", "service"
            } and not key.startswith("_"):
                log_payload[key] = val

        return json.dumps(log_payload, default=str)


def setup_logging() -> logging.Logger:
    """Configure root logger with structured JSON formatting."""
    settings = get_settings()
    log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Avoid duplicate handlers if setup is invoked multiple times
    if not root_logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(log_level)
        handler.setFormatter(StructuredJsonFormatter(service_name=settings.APP_NAME.lower()))
        root_logger.addHandler(handler)
    else:
        for handler in root_logger.handlers:
            handler.setLevel(log_level)
            handler.setFormatter(StructuredJsonFormatter(service_name=settings.APP_NAME.lower()))

    # Suppress overly verbose third-party loggers if needed
    logging.getLogger("uvicorn.access").setLevel(log_level)

    return logging.getLogger(settings.APP_NAME.lower())
