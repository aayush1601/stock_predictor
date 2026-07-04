"""Structured logging setup using structlog with a stdlib fallback.

Emits JSON in production and human-readable console logs in development. A single
``configure_logging`` call at startup wires everything; ``get_logger`` returns a
bound logger anywhere in the codebase.
"""
from __future__ import annotations

import logging
import sys

try:
    import structlog

    _HAS_STRUCTLOG = True
except ImportError:  # pragma: no cover - structlog is a core dep but stay safe
    _HAS_STRUCTLOG = False


def configure_logging(level: str = "INFO", *, json_logs: bool = False) -> None:
    """Configure process-wide logging. Idempotent."""
    log_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(format="%(message)s", stream=sys.stdout, level=log_level)

    if not _HAS_STRUCTLOG:
        return

    processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
    ]
    processors.append(
        structlog.processors.JSONRenderer()
        if json_logs
        else structlog.dev.ConsoleRenderer()
    )
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str = "equity_research"):
    """Return a structured logger (or stdlib logger if structlog is absent)."""
    if _HAS_STRUCTLOG:
        return structlog.get_logger(name)
    return logging.getLogger(name)
