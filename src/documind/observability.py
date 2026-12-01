"""Structured logging configuration."""

import logging

import structlog


def configure_logging(level: str, json: bool) -> None:
    """Configure structlog for the whole process.

    Args:
        level: Minimum level name, for example "INFO".
        json: Render events as JSON lines instead of coloured console output.
    """
    renderer: structlog.typing.Processor = (
        structlog.processors.JSONRenderer() if json else structlog.dev.ConsoleRenderer()
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.format_exc_info,
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            logging.getLevelNamesMapping()[level.upper()]
        ),
        cache_logger_on_first_use=False,
    )
