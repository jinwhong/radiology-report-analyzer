"""
Middleware for request tracking and logging.
"""

import time
import logging
from typing import Callable
from fastapi import Request, Response
from fastapi.responses import JSONResponse

from core.logging_utils import (
    generate_request_id, 
    set_request_context, 
    get_request_id,
    ContextLogger
)

logger = ContextLogger(logging.getLogger(__name__))


async def request_tracking_middleware(request: Request, call_next: Callable) -> Response:
    """
    Middleware to track requests with correlation IDs and performance metrics.
    """
    # Generate request ID if not provided
    request_id = request.headers.get("X-Request-ID") or generate_request_id()
    start_time = time.time()
    
    # Set request context for this async context
    set_request_context(request_id, start_time)
    
    # Log request start
    logger.info(
        f"Request started: {request.method} {request.url.path}",
        method=request.method,
        path=request.url.path,
        query_params=str(request.query_params),
        user_agent=request.headers.get("user-agent"),
        client_ip=request.client.host if request.client else None
    )
    
    try:
        # Process request
        response = await call_next(request)
        
        # Calculate duration
        duration = round(time.time() - start_time, 3)
        
        # Log successful response
        logger.info(
            f"Request completed: {request.method} {request.url.path}",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_seconds=duration,
            response_size=len(getattr(response, 'body', b''))
        )
        
        # Add request ID to response headers
        response.headers["X-Request-ID"] = request_id
        
        return response
        
    except Exception as e:
        # Calculate duration for failed requests
        duration = round(time.time() - start_time, 3)
        
        # Log error
        logger.error(
            f"Request failed: {request.method} {request.url.path}",
            exc_info=True,
            method=request.method,
            path=request.url.path,
            duration_seconds=duration,
            error_type=type(e).__name__,
            error_message=str(e)
        )
        
        # Return error response with request ID
        error_response = JSONResponse(
            status_code=500,
            content={"detail": "Internal server error", "request_id": request_id}
        )
        error_response.headers["X-Request-ID"] = request_id
        
        return error_response


async def translation_metrics_middleware(request: Request, call_next: Callable) -> Response:
    """
    Middleware specifically for tracking translation-related API metrics.
    """
    # Only apply to translation endpoints
    if not request.url.path.startswith("/llm/"):
        return await call_next(request)
    
    start_time = time.time()
    request_id = get_request_id()
    
    # Log translation request details
    logger.info(
        "Translation API request started",
        endpoint=request.url.path,
        method=request.method,
        content_type=request.headers.get("content-type")
    )
    
    try:
        response = await call_next(request)
        duration = round(time.time() - start_time, 3)
        
        # Log translation API metrics
        logger.info(
            "Translation API request completed",
            endpoint=request.url.path,
            status_code=response.status_code,
            duration_seconds=duration,
            success=200 <= response.status_code < 300
        )
        
        return response
        
    except Exception as e:
        duration = round(time.time() - start_time, 3)
        
        logger.error(
            "Translation API request failed",
            exc_info=True,
            endpoint=request.url.path,
            duration_seconds=duration,
            error_type=type(e).__name__,
            error_message=str(e)
        )
        
        raise  # Re-raise to let the main error handler deal with it


class DatabaseMetricsMiddleware:
    """
    Middleware for tracking database operation metrics.
    Can be used as a context manager for database operations.
    """
    
    def __init__(self, operation_name: str):
        self.operation_name = operation_name
        self.start_time = None
        self.logger = ContextLogger(logging.getLogger(f"database.{operation_name}"))
    
    def __enter__(self):
        self.start_time = time.time()
        self.logger.debug(f"Database operation started: {self.operation_name}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = round(time.time() - self.start_time, 3)
        
        if exc_type is None:
            self.logger.info(
                f"Database operation completed: {self.operation_name}",
                operation=self.operation_name,
                duration_seconds=duration,
                success=True
            )
        else:
            exc_info = (exc_type, exc_val, exc_tb)
            self.logger.error(
                f"Database operation failed: {self.operation_name}",
                exc_info=exc_info,
                operation=self.operation_name,
                duration_seconds=duration,
                success=False,
                error_type=exc_type.__name__ if exc_type else None,
                error_message=str(exc_val) if exc_val else None
            )


class LLMMetricsContext:
    """
    Context manager for tracking LLM API call metrics.
    """
    
    def __init__(self, provider: str, operation: str):
        self.provider = provider
        self.operation = operation
        self.start_time = None
        self.logger = ContextLogger(logging.getLogger(f"llm.{provider}"))
    
    def __enter__(self):
        self.start_time = time.time()
        self.logger.info(
            f"LLM API call started: {self.provider}/{self.operation}",
            provider=self.provider,
            operation=self.operation
        )
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = round(time.time() - self.start_time, 3)
        
        if exc_type is None:
            self.logger.info(
                f"LLM API call completed: {self.provider}/{self.operation}",
                provider=self.provider,
                operation=self.operation,
                duration_seconds=duration,
                success=True
            )
        else:
            exc_info = (exc_type, exc_val, exc_tb)
            self.logger.error(
                f"LLM API call failed: {self.provider}/{self.operation}",
                exc_info=exc_info,
                provider=self.provider,
                operation=self.operation,
                duration_seconds=duration,
                success=False,
                error_type=exc_type.__name__ if exc_type else None,
                error_message=str(exc_val) if exc_val else None
            )
