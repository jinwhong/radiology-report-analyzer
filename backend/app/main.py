import logging
import time
import sys
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

# Add parent directory to Python path for imports
sys.path.append(str(Path(__file__).parent.parent))

from app.config import settings
from core.exceptions import BaseAPIException
from core.logging_utils import setup_structured_logging, ContextLogger, get_request_id
from core.middleware import request_tracking_middleware, translation_metrics_middleware
from core.config_logger import log_comprehensive_configuration
from api.routers import health_router, upload_router, reports_router, llm_router, ner_router, entities_router
from database import init_db, close_db
from app.dependencies import get_translation_queue_service


# Configure enhanced structured logging
setup_structured_logging(log_level=settings.log_level, use_json=settings.environment == "production")
logger = ContextLogger(logging.getLogger(__name__))


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting Radiology Report Analyzer API")
    
    # Log comprehensive configuration information
    log_comprehensive_configuration(settings)
    
    # Initialize database if configured
    if settings.database_url:
        logger.info(f"🗄️  Initializing database ({settings.database_type})")
        try:
            await init_db()
            logger.info("✅ Database initialized successfully")
        except Exception as e:
            logger.error(f"❌ Failed to initialize database: {e}")
            # Continue without database - JSON files will still work
    else:
        logger.info("📂 Using JSON file storage (no database configured)")

    # Start translation queue workers
    translation_queue = get_translation_queue_service()
    await translation_queue.start()

    logger.info("🚀 Radiology Report Analyzer API startup complete!")
    logger.info("📍 API Documentation available at: /docs")

    yield

    # Shutdown
    logger.info("🛑 Shutting down Radiology Report Analyzer API")
    
    # Flush Langfuse events if available
    try:
        from langfuse import Langfuse
        langfuse = Langfuse()
        langfuse.flush()
        logger.info("✅ Langfuse events flushed")
    except Exception as e:
        logger.debug(f"Langfuse flush skipped: {str(e)}")
    
    if settings.database_url:
        await close_db()
        logger.info("✅ Database connections closed")

    # Stop translation queue
    try:
        await translation_queue.stop()
    except Exception as exc:
        logger.warning("Failed to stop translation queue", error=str(exc))


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.debug,
    lifespan=lifespan
)

# CORS middleware - handle wildcard properly
cors_origins = settings.backend_cors_origins
if cors_origins == ["*"]:
    # For wildcard, disable credentials to comply with CORS spec
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["*"],
    )
else:
    # For specific origins, allow credentials
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["*"],
    )

# Mount static files for serving PDFs
app.mount("/pdfs", StaticFiles(directory=str(settings.upload_dir)), name="pdfs")


# Exception handlers
@app.exception_handler(BaseAPIException)
async def api_exception_handler(request: Request, exc: BaseAPIException):
    """Handle custom API exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=exc.headers
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions with request correlation"""
    request_id = get_request_id()
    logger.error(
        f"Unexpected error: {str(exc)}",
        exc_info=True,
        error_type=type(exc).__name__,
        request_path=request.url.path,
        request_method=request.method
    )
    
    content = {"detail": "Internal server error"}
    if request_id:
        content["request_id"] = request_id
        
    return JSONResponse(
        status_code=500,
        content=content
    )


# Enhanced request tracking middleware
@app.middleware("http")
async def enhanced_request_logging(request: Request, call_next):
    """Enhanced request logging with correlation IDs and CORS support"""
    # Apply request tracking middleware
    response = await request_tracking_middleware(request, call_next)
    
    # Handle CORS headers (keep existing CORS functionality)
    origin = request.headers.get("origin")
    if origin:
        logger.debug(f"CORS Request from origin: {origin}", origin=origin)
        
        if request.method == "OPTIONS":
            logger.debug(
                "CORS Preflight request",
                method=request.method,
                path=request.url.path,
                request_method=request.headers.get('access-control-request-method'),
                request_headers=request.headers.get('access-control-request-headers')
            )
    
        # Add explicit CORS headers if origin is present
        if settings.backend_cors_origins == ["*"] or origin in settings.backend_cors_origins:
            if settings.backend_cors_origins == ["*"]:
                response.headers["Access-Control-Allow-Origin"] = "*"
                response.headers["Access-Control-Expose-Headers"] = "*"
            else:
                response.headers["Access-Control-Allow-Origin"] = origin
                response.headers["Access-Control-Allow-Credentials"] = "true"
                response.headers["Access-Control-Expose-Headers"] = "*"
            
            logger.debug(f"Added CORS headers for origin: {origin}", origin=origin)
    
    return response


# Translation-specific metrics middleware
@app.middleware("http")
async def translation_metrics(request: Request, call_next):
    """Track metrics for translation API endpoints"""
    return await translation_metrics_middleware(request, call_next)


# Include routers
app.include_router(health_router)
app.include_router(upload_router)
app.include_router(reports_router)
app.include_router(llm_router)
app.include_router(ner_router)
app.include_router(entities_router)


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": f"Welcome to {settings.app_name}",
        "version": settings.app_version,
        "environment": settings.environment,
        "docs": "/docs",
        "health": "/health"
    }


if __name__ == "__main__":
    import uvicorn
    import time
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
