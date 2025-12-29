"""Structured logging with rich formatting."""

import logging
import sys
from typing import Any

from rich.console import Console
from rich.logging import RichHandler

from src.config import get_settings


_console = Console(stderr=True)
_logger: logging.Logger | None = None


def get_logger(name: str = "video-automation") -> logging.Logger:
    """Get or create the application logger."""
    global _logger

    if _logger is not None:
        return _logger

    settings = get_settings()

    logging.basicConfig(
        level=settings.log_level,
        format="%(message)s",
        datefmt="[%X]",
        handlers=[
            RichHandler(
                console=_console,
                rich_tracebacks=True,
                tracebacks_show_locals=settings.debug,
            )
        ],
    )

    _logger = logging.getLogger(name)
    return _logger


class Logger:
    """Static logger interface for convenience."""

    @staticmethod
    def debug(msg: str, **kwargs: Any) -> None:
        get_logger().debug(msg, extra=kwargs)

    @staticmethod
    def info(msg: str, **kwargs: Any) -> None:
        get_logger().info(msg, extra=kwargs)

    @staticmethod
    def warning(msg: str, **kwargs: Any) -> None:
        get_logger().warning(msg, extra=kwargs)

    @staticmethod
    def error(msg: str, **kwargs: Any) -> None:
        get_logger().error(msg, extra=kwargs)

    @staticmethod
    def exception(msg: str, **kwargs: Any) -> None:
        get_logger().exception(msg, extra=kwargs)

    @staticmethod
    def critical(msg: str, **kwargs: Any) -> None:
        get_logger().critical(msg, extra=kwargs)
