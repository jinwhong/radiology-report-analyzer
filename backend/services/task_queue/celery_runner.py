"""Helpers for interacting with Celery from the FastAPI application."""

import asyncio
import logging
from typing import Any, Dict

from celery.exceptions import TimeoutError as CeleryTimeout

from app.config import settings
from celery_app import celery_app
from core.exceptions import LLMServiceError

logger = logging.getLogger(__name__)

TRANSLATION_TASK = "tasks.translation.translate_report"
TRANSLATION_QUEUE = "translation"


async def submit_translation_task(report_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Submit a translation task to Celery and wait for the result."""
    async_result = celery_app.send_task(
        TRANSLATION_TASK,
        args=[report_id, payload],
        queue=TRANSLATION_QUEUE,
    )

    logger.info(
        "Submitted translation task",
        extra={"task_id": async_result.id, "report_id": report_id},
    )

    timeout = settings.celery_task_result_timeout

    try:
        result = await asyncio.to_thread(async_result.get, timeout=timeout)
        return result
    except CeleryTimeout as exc:
        logger.error(
            "Translation task timed out",
            extra={"task_id": async_result.id, "report_id": report_id, "timeout": timeout},
        )
        async_result.forget()
        raise LLMServiceError("Translation timed out. Please try again later.") from exc
    except Exception:
        logger.exception(
            "Translation task failed",
            extra={"task_id": async_result.id, "report_id": report_id},
        )
        async_result.forget()
        raise
    finally:
        if async_result.ready():
            try:
                async_result.forget()
            except Exception:  # pragma: no cover - best effort cleanup
                logger.debug(
                    "Failed to forget Celery task result",
                    extra={"task_id": async_result.id},
                )

