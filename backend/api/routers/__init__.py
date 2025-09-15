from .health import router as health_router
from .upload import router as upload_router
from .reports import router as reports_router
from .llm import router as llm_router
from .ner import router as ner_router
from .entities import router as entities_router

__all__ = [
    "health_router",
    "upload_router", 
    "reports_router",
    "llm_router",
    "ner_router",
    "entities_router"
]