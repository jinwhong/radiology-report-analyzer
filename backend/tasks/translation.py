"""Celery tasks related to translation workflows."""

import asyncio
import logging
from typing import Any, Dict, Optional

from celery.utils.log import get_task_logger

from api.schemas import TranslationRequest
from app.config import settings
from celery_app import celery_app
from fastapi.encoders import jsonable_encoder
from core.exceptions import LLMServiceError
from services.llm.translation import TranslationService
from services.llm.workflows import translate_report_workflow

logger = get_task_logger(__name__)
_module_logger = logging.getLogger(__name__)

_translation_service = TranslationService(
    translation_mode=settings.translation_mode,
)

_worker_loop: Optional[asyncio.AbstractEventLoop] = None


def _ensure_worker_loop() -> asyncio.AbstractEventLoop:
    """Return an event loop dedicated to this Celery worker process."""
    global _worker_loop
    if _worker_loop is None:
        _worker_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(_worker_loop)
        _module_logger.debug("Created new event loop for Celery worker")
    return _worker_loop


async def _run_translation_async(
    report_id: str,
    task_payload: Dict[str, Any],
) -> Dict[str, Any]:
    """Execute translation workflow inside an event loop."""

    request_model = TranslationRequest(**task_payload.get("request", {}))
    report_payload = task_payload.get("report")

    logger.info(
        "Processing translation task",
        extra={
            "report_id": report_id,
            "difficulty_threshold": request_model.difficulty_threshold
            or settings.entity_difficulty_threshold,
        },
    )

    result = await translate_report_workflow(
        report_id=report_id,
        request=request_model,
        report=report_payload,
        translation_service=_translation_service,
    )

    if not result:
        logger.error(
            "Translation workflow returned no data",
            extra={"report_id": report_id},
        )
        raise LLMServiceError("Translation result was empty")

    logger.info(
        "Translation task completed",
        extra={
            "report_id": report_id,
            "provider_used": result.get("provider_used"),
        },
    )

    return result


@celery_app.task(name="tasks.translation.translate_report", queue="translation")
def translate_report_task(report_id: str, task_payload: Dict[str, Any]) -> Dict[str, Any]:
    """Execute the translation workflow in a Celery worker."""
    loop = _ensure_worker_loop()
    try:
        raw_result = loop.run_until_complete(_run_translation_async(report_id, task_payload))
        return jsonable_encoder(raw_result)
    except Exception as exc:  # pragma: no cover - surfaced via Celery
        logger.exception(
            "Translation task failed",
            extra={"report_id": report_id, "error_type": type(exc).__name__},
        )
        raise


__all__ = ["translate_report_task"]


