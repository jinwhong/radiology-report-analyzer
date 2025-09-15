"""
Logging utilities for request tracking and structured logging.
"""

import logging
import uuid
import time
from typing import Dict, Any, Optional
from contextvars import ContextVar
from datetime import datetime

# Context variable to store request ID across async calls
request_id_var: ContextVar[Optional[str]] = ContextVar('request_id', default=None)
request_start_time_var: ContextVar[Optional[float]] = ContextVar('request_start_time', default=None)


class RequestContextFilter(logging.Filter):
    """
    Logging filter that adds request context to log records.
    """
    
    def filter(self, record: logging.LogRecord) -> bool:
        """Add request context to log record"""
        record.request_id = request_id_var.get()
        record.correlation_id = request_id_var.get()  # Alias for compatibility
        
        # Add request timing if available
        start_time = request_start_time_var.get()
        if start_time:
            record.request_duration = round(time.time() - start_time, 3)
        else:
            record.request_duration = None
            
        return True


class StructuredFormatter(logging.Formatter):
    """
    Structured JSON formatter for consistent log output.
    """
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as structured JSON"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        
        # Add request context if available
        if hasattr(record, 'request_id') and record.request_id:
            log_entry["request_id"] = record.request_id
            
        if hasattr(record, 'request_duration') and record.request_duration is not None:
            log_entry["request_duration"] = record.request_duration
            
        # Add exception info if present
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
            
        # Add any extra fields
        extra_fields = getattr(record, 'extra_fields', {})
        if extra_fields:
            log_entry.update(extra_fields)
            
        return self.format_json(log_entry)
    
    def format_json(self, log_entry: Dict[str, Any]) -> str:
        """Format log entry as JSON string"""
        import json
        try:
            return json.dumps(log_entry, default=str, ensure_ascii=False)
        except (TypeError, ValueError):
            # Fallback to simple string format if JSON serialization fails
            return f"{log_entry.get('timestamp')} - {log_entry.get('level')} - {log_entry.get('message')}"


def get_request_id() -> Optional[str]:
    """Get current request ID from context"""
    return request_id_var.get()


def set_request_context(request_id: str, start_time: Optional[float] = None) -> None:
    """Set request context for current async context"""
    request_id_var.set(request_id)
    if start_time:
        request_start_time_var.set(start_time)


def generate_request_id() -> str:
    """Generate a new unique request ID"""
    return str(uuid.uuid4())


def log_with_context(logger: logging.Logger, level: int, message: str, **extra_fields) -> None:
    """Log message with additional context fields"""
    # Create a copy of the logger record
    record = logger.makeRecord(
        logger.name, level, "", 0, message, (), None
    )
    
    # Add extra fields
    record.extra_fields = extra_fields
    
    # Log the record
    logger.handle(record)


def get_logger_with_context(name: str) -> logging.Logger:
    """Get logger with request context filter applied"""
    logger = logging.getLogger(name)
    
    # Add request context filter if not already present
    context_filter = RequestContextFilter()
    if not any(isinstance(f, RequestContextFilter) for f in logger.filters):
        logger.addFilter(context_filter)
    
    return logger


# Enhanced logger class with context support
class ContextLogger:
    """Logger wrapper that automatically includes request context"""
    
    def __init__(self, logger: logging.Logger):
        self.logger = logger
        # Ensure context filter is applied
        context_filter = RequestContextFilter()
        if not any(isinstance(f, RequestContextFilter) for f in logger.filters):
            logger.addFilter(context_filter)
    
    def debug(self, message: str, **extra_fields):
        """Log debug message with context"""
        self._log(logging.DEBUG, message, **extra_fields)
    
    def info(self, message: str, **extra_fields):
        """Log info message with context"""
        self._log(logging.INFO, message, **extra_fields)
    
    def warning(self, message: str, **extra_fields):
        """Log warning message with context"""
        self._log(logging.WARNING, message, **extra_fields)
    
    def error(self, message: str, exc_info=None, **extra_fields):
        """Log error message with context"""
        self._log(logging.ERROR, message, exc_info=exc_info, **extra_fields)
    
    def _log(self, level: int, message: str, exc_info=None, **extra_fields):
        """Internal logging method"""
        if self.logger.isEnabledFor(level):
            record = self.logger.makeRecord(
                self.logger.name, level, "", 0, message, (), exc_info
            )
            record.extra_fields = extra_fields
            self.logger.handle(record)


def setup_structured_logging(log_level: str = "INFO", use_json: bool = False) -> None:
    """
    Setup structured logging configuration.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
        use_json: Whether to use JSON structured formatting
    """
    # Configure root logger
    root_logger = logging.getLogger()
    
    # Clear existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Create console handler
    console_handler = logging.StreamHandler()
    
    if use_json:
        # Use structured JSON formatter
        formatter = StructuredFormatter()
    else:
        # Use enhanced text formatter with context
        class EnhancedTextFormatter(logging.Formatter):
            """Custom formatter that includes extra fields in text format"""
            
            def format(self, record):
                # Format the base message
                base_format = (
                    "%(asctime)s - %(levelname)s - %(name)s - "
                    "%(funcName)s:%(lineno)d - [req:%(request_id)s] - %(message)s"
                )
                basic_formatter = logging.Formatter(base_format)
                formatted_message = basic_formatter.format(record)
                
                # Add extra fields if present
                extra_fields = getattr(record, 'extra_fields', {})
                if extra_fields:
                    # Filter to important business metrics for entity translation
                    important_fields = [
                        'entities_total', 'entities_reused_from_database', 'entities_newly_translated_by_llm',
                        'entities_reused_from_cache', 'entity_reuse_rate', 'new_translation_rate',
                        'reuse_percentage', 'database_efficiency', 'cache_efficiency_summary',
                        'database_efficiency_summary', 'new_knowledge_added'
                    ]
                    
                    # Build extra info string with important fields
                    extra_info = []
                    for field in important_fields:
                        if field in extra_fields:
                            extra_info.append(f"{field}={extra_fields[field]}")
                    
                    # Add other fields that aren't in the important list but might be useful
                    for key, value in extra_fields.items():
                        if key not in important_fields and key not in ['report_id', 'success', 'provider_used']:
                            extra_info.append(f"{key}={value}")
                    
                    if extra_info:
                        formatted_message += f" | {' | '.join(extra_info)}"
                
                return formatted_message
        
        formatter = EnhancedTextFormatter()
    
    console_handler.setFormatter(formatter)
    
    # Add context filter
    context_filter = RequestContextFilter()
    console_handler.addFilter(context_filter)
    
    # Set level and add handler
    level = getattr(logging, log_level.upper(), logging.INFO)
    console_handler.setLevel(level)
    root_logger.setLevel(level)
    root_logger.addHandler(console_handler)