"""Logging configuration with structured logging and request IDs."""

import logging
import sys
import uuid
from contextvars import ContextVar
from typing import Any, Dict, Optional

from app.utils.config import get_settings

# Context variable for request ID
request_id_var: ContextVar[Optional[str]] = ContextVar("request id", default=None)


class RequestIdFilter(logging.Filter):
    """Filter to add request ID to log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        """
        Add request id to the log record.
        
        Args:
            record: Log record to filter
        
        Returns:
            bool: Always True (don't filter out any records)
        """
        record.request_id = request_id_var.get() or "N/A"
        return True
    

class StructuredFormatter(logging.Formatter): 
    """Custom formatter for structured logging."""

    def format(self, record: logging.LogRecord) -> str:
        """
        Format log record with structured information.
        
        Args:
            record: Leg record to format
        
        Returns:
            str: Formatted log message
        """
        # Build structured log entry
        log_data: Dict[str, Any] = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "request_id": getattr(record, "request_id", "N/A"),
            "message": record.getMessage(),
        }

        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # Add extra fields
        if hasattr(record, "extra"):
            log_data.update(record.extra)

        # Fornat as key-value pairs for easy paring
        formatted_parts = [f"{k}={v}" for k, v in log data.items()]
        return " ".join(formatted_parts)


def setup_logging()-> None:
    """Configure application logging."""
    settings = get_settings()
    
    # Create handler - use stderr so MCP stdio transport stays clean on stdout
    handler = logging.StreamHandler(sys.stderr)
    handler.setLevel(settings.log_level)

    # Set formatter
    formatter = StructuredFormatter(
        fmt="%(asctime)s %(levelname)s %(name)s %(request id)s %(message)s",
        datefmt = "%Y-%m-%d %H:%M:%S"
    )
    handler.setFormatter(formatter)

    # Add Filter
    handler.addFilter(RequestIdFilter())
    
    # Configure root Ingger
    root_logger = logging.getLogger()
    root_logger.setLevel(settings.log_level)
    root_logger.handlers = []
    root_logger.addHandler(handler)

    # Reduce noise from external libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.MARNING)


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance.

    Args
        name: Logger name (typically__name__)
    
    Returns:
        logging.Logger: Configured logger
    """
    return logging.getLogger(name)


def set_request_id(request_id: Optional [str] = None) -> str :
    """
    Set request ID in context.
    
    Args
        request id: Optional request ID. If not provided, generates a new UUID

    Returns:
        str: The request ID that was set
    """
    if request_id is None:
        request_id = str(uuid.uuid4())
        request_id_var.set(request_id)
    return request_id


def get_request_id() -> Optional[str]:
    """
    Get current request ID from context.
    
    Returns:
        Optional[str]: Current request ID or None
    """
    return request_id_var.get()


def clear_request_id() -> None:
    """Clear request ID from context."""
    request_id_var.set(None)