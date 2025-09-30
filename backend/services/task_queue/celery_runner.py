"""Helpers for interacting with Celery from the FastAPI application."""

import asyncio
import logging
import math
import time
from typing import Any, Dict, Tuple

from celery import states
from celery.exceptions import TimeoutError as CeleryTimeout

from app.config import settings
from celery_app import celery_app
from core.exceptions import LLMServiceError

_FAILURE_STATE_NAMES = ("FAILURE", "REVOKED", "REJECTED")
FAILURE_STATES = {getattr(states, name) for name in _FAILURE_STATE_NAMES if hasattr(states, name)}

logger = logging.getLogger(__name__)

TRANSLATION_TASK = "tasks.translation.translate_report"
TRANSLATION_QUEUE = "translation"


def _collect_worker_metrics() -> Tuple[int, int, int]:
    """Return (total_concurrency, active_tasks, queued_tasks) snapshot from Celery."""
    try:
        inspect = celery_app.control.inspect(timeout=1.0)
        if inspect is None:
            return 0, 0, 0

        stats = inspect.stats() or {}
        total_concurrency = 0
        for worker_data in stats.values():
            pool = worker_data.get("pool") or {}
            max_concurrency = pool.get("max-concurrency")
            if isinstance(max_concurrency, int):
                total_concurrency += max_concurrency

        active_info = inspect.active() or {}
        reserved_info = inspect.reserved() or {}
        scheduled_info = inspect.scheduled() or {}

        active_count = sum(len(tasks or []) for tasks in active_info.values())
        queued_count = sum(len(tasks or []) for tasks in reserved_info.values())
        queued_count += sum(len(tasks or []) for tasks in scheduled_info.values())

        return total_concurrency, active_count, queued_count
    except Exception:
        logger.debug("Failed to inspect Celery worker state", exc_info=True)
        return 0, 0, 0


def _calculate_dynamic_timeout(base_timeout: int) -> int:
    """Scale the wait window based on current Celery load."""
    if base_timeout <= 0:
        base_timeout = 60

    total_concurrency, active, queued = _collect_worker_metrics()

    configured_concurrency = max(settings.celery_worker_concurrency, 1)
    concurrency = total_concurrency or configured_concurrency

    queue_depth = active + queued
    if queue_depth <= 0:
        return base_timeout

    waves = max(1, math.ceil(queue_depth / max(concurrency, 1)))
    # Add a small buffer so the final wave has time to finish.
    waves += 1
    max_wait = base_timeout * waves

    max_timeout = settings.celery_task_result_max_timeout
    if max_timeout and max_timeout > 0:
        max_wait = min(max_wait, max_timeout)
        if max_timeout < base_timeout:
            return max_wait

    return max(base_timeout, max_wait)


async def _get_task_meta(async_result) -> Dict[str, Any]:
    """Fetch task metadata from the result backend in a thread executor."""
    return await asyncio.to_thread(async_result.backend.get_task_meta, async_result.id)


async def _await_task_meta(async_result) -> Dict[str, Any]:
    return await _get_task_meta(async_result)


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

    base_timeout = settings.celery_task_result_timeout
    dynamic_timeout = await asyncio.to_thread(_calculate_dynamic_timeout, base_timeout)
    if dynamic_timeout > base_timeout:
        logger.info(
            "Extended Celery result wait window",
            extra={
                "task_id": async_result.id,
                "report_id": report_id,
                "base_timeout": base_timeout,
                "dynamic_timeout": dynamic_timeout,
            },
        )

    start_time = time.monotonic()
    deadline = start_time + float(dynamic_timeout)
    poll_interval = max(1.0, float(settings.celery_task_poll_interval))
    poll_count = 0

    try:
        while True:
            meta = await _get_task_meta(async_result)
            state = meta.get("status")

            if state == states.SUCCESS:
                return meta.get("result")

            if state in FAILURE_STATES:
                reason = meta.get("result")
                logger.error(
                    "Translation task reported failure state",
                    extra={
                        "task_id": async_result.id,
                        "report_id": report_id,
                        "state": state,
                        "reason": repr(reason),
                    },
                )
                await asyncio.to_thread(async_result.forget)
                raise LLMServiceError(
                    "Translation worker reported failure: "
                    f"{state or 'unknown'}"
                )

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                logger.error(
                    "Translation task exceeded wait window",
                    extra={
                        "task_id": async_result.id,
                        "report_id": report_id,
                        "elapsed_seconds": round(time.monotonic() - start_time, 1),
                        "wait_window": dynamic_timeout,
                        "state": state,
                    },
                )
                await asyncio.to_thread(async_result.forget)
                raise LLMServiceError(
                    "Translation task did not complete before the timeout window. "
                    "Please retry later or check the translation status endpoint."
                )

            poll_count += 1
            if poll_count % 4 == 0:
                logger.info(
                    "Waiting for translation task result",
                    extra={
                        "task_id": async_result.id,
                        "report_id": report_id,
                        "elapsed_seconds": round(time.monotonic() - start_time, 1),
                        "wait_window": dynamic_timeout,
                        "state": state,
                    },
                )

            sleep_for = min(poll_interval, max(1.0, remaining / 5))
            await asyncio.sleep(sleep_for)

    except CeleryTimeout as exc:
        elapsed = time.monotonic() - start_time
        logger.error(
            "Translation task timed out waiting for backend",
            extra={
                "task_id": async_result.id,
                "report_id": report_id,
                "elapsed_seconds": round(elapsed, 1),
                "wait_window": dynamic_timeout,
            },
        )
        await asyncio.to_thread(async_result.forget)
        raise LLMServiceError(
            "Translation timed out while waiting for the worker result. "
            "Please retry later or check the translation status endpoint."
        ) from exc
    except Exception:
        logger.exception(
            "Translation task failed",
            extra={"task_id": async_result.id, "report_id": report_id},
        )
        await asyncio.to_thread(async_result.forget)
        raise
    finally:
        try:
            ready = await asyncio.to_thread(async_result.ready)
        except Exception:
            logger.debug(
                "Failed to verify Celery task state during cleanup",
                extra={"task_id": async_result.id},
                exc_info=True,
            )
            return

        if ready:
            try:
                await asyncio.to_thread(async_result.forget)
            except Exception:
                logger.debug(
                    "Failed to forget Celery task result",
                    extra={"task_id": async_result.id},
                )




