"""Celery application instance for background task processing."""

import logging

from celery import Celery

from app.config import settings

logger = logging.getLogger(__name__)

celery_app = Celery(
    "wholebody_patient_report",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    task_track_started=True,
    worker_prefetch_multiplier=settings.celery_worker_prefetch_multiplier,
    task_soft_time_limit=settings.celery_task_soft_time_limit,
    task_time_limit=settings.celery_task_time_limit,
    broker_connection_retry_on_startup=True,
    task_default_queue="translation",
)

# Autodiscover task modules
celery_app.autodiscover_tasks(["tasks"])

logger.info(
    "Celery application configured",
    extra={
        "broker": settings.celery_broker_url,
        "backend": settings.celery_result_backend,
        "default_queue": "translation",
    },
)

__all__ = ["celery_app"]
