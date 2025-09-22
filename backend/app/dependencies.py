from functools import lru_cache
from typing import Annotated, Optional
from fastapi import Depends
import logging

from app.config import settings
from services.report_service import ReportService
from services.pdf_parser import PDFParser
from services.llm.service import llm_service
from services.llm.enhanced_translation import DatabaseEnhancedTranslationService
from services.llm.translation_queue import get_translation_queue, TranslationQueue
from services.llm.impression import ImpressionService
from core.logging_utils import ContextLogger
from core.config_logger import log_translation_service_startup

# Langfuse imports with fallback
try:
    from langfuse import Langfuse, get_client
    LANGFUSE_AVAILABLE = True
except ImportError:
    LANGFUSE_AVAILABLE = False

logger = ContextLogger(logging.getLogger(__name__))


@lru_cache()
def get_pdf_parser() -> PDFParser:
    """Get PDF parser instance"""
    return PDFParser()


@lru_cache()
def get_report_service(
    pdf_parser: Annotated[PDFParser, Depends(get_pdf_parser)]
) -> ReportService:
    """Get report service instance"""
    return ReportService(pdf_parser=pdf_parser)


@lru_cache()
def get_translation_service() -> DatabaseEnhancedTranslationService:
    """Get enhanced translation service instance with database integration"""
    # Determine configuration
    if hasattr(settings, 'translation_mode'):
        translation_mode = settings.translation_mode
        difficulty_threshold = getattr(settings, 'entity_difficulty_threshold', 6)
        service = DatabaseEnhancedTranslationService(
            translation_mode=translation_mode,
            difficulty_threshold=difficulty_threshold
        )
    else:
        # Backward compatibility
        translation_mode = "batch" if settings.use_batch_translation else "individual"
        difficulty_threshold = getattr(settings, 'entity_difficulty_threshold', 6)
        service = DatabaseEnhancedTranslationService(
            translation_mode=translation_mode,
            difficulty_threshold=difficulty_threshold
        )
    
    # Log service initialization on first creation
    logger.info("🔧 Translation service initialized", 
                translation_mode=translation_mode,
                difficulty_threshold=difficulty_threshold,
                service_type="DatabaseEnhancedTranslationService")
    
    return service


@lru_cache()
def get_impression_service() -> ImpressionService:
    """Get impression service instance"""
    return ImpressionService()


@lru_cache()
def get_langfuse_client() -> Optional[object]:
    """Get Langfuse client instance for tracing"""
    if not LANGFUSE_AVAILABLE:
        logger.warning("Langfuse not available - tracing will be disabled")
        return None
    
    try:
        # Initialize global client with environment variables
        # Client will automatically read LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_HOST
        client = get_client()
        logger.info("🔍 Langfuse client initialized successfully")
        return client
    except Exception as e:
        logger.warning(f"Failed to initialize Langfuse client: {e}")
        return None


# Convenience type aliases for dependency injection
PDFParserDep = Annotated[PDFParser, Depends(get_pdf_parser)]
ReportServiceDep = Annotated[ReportService, Depends(get_report_service)]
TranslationServiceDep = Annotated[DatabaseEnhancedTranslationService, Depends(get_translation_service)]
ImpressionServiceDep = Annotated[ImpressionService, Depends(get_impression_service)]
LangfuseDep = Annotated[Optional[object], Depends(get_langfuse_client)]


@lru_cache()
def get_translation_queue_service():
    """Lazy-initialized translation queue."""
    return get_translation_queue(
        worker_count=settings.translation_queue_workers,
        maxsize=settings.translation_queue_maxsize,
    )


TranslationQueueDep = Annotated[TranslationQueue, Depends(get_translation_queue_service)]
