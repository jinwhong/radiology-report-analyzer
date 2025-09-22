import asyncio
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Awaitable, Callable, Dict, Optional, Any


logger = logging.getLogger(__name__)


TranslationJobCallable = Callable[[], Awaitable[Any]]


@dataclass
class TranslationQueueJob:
    """Metadata for queued translation jobs used for observability."""

    job_id: str
    description: str
    enqueued_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None


class TranslationQueue:
    """Async queue for serialization of translation work."""

    def __init__(self, worker_count: int = 1, maxsize: int = 0):
        if worker_count < 1:
            raise ValueError("worker_count must be >= 1")

        self._queue: asyncio.Queue[
            Optional[tuple[str, TranslationJobCallable, asyncio.Future, TranslationQueueJob]]
        ] = asyncio.Queue(maxsize=maxsize) if maxsize > 0 else asyncio.Queue()
        self._worker_count = worker_count
        self._workers: list[asyncio.Task] = []
        self._started = False
        self._jobs: Dict[str, TranslationQueueJob] = {}
        self._lock = asyncio.Lock()

    async def start(self) -> None:
        if self._started:
            return

        logger.info(
            "Starting translation queue (workers=%s, maxsize=%s)",
            self._worker_count,
            self._queue.maxsize or "unbounded",
        )
        self._started = True
        for index in range(self._worker_count):
            worker = asyncio.create_task(self._worker(index), name=f"translation-worker-{index}")
            self._workers.append(worker)

    async def stop(self) -> None:
        if not self._started:
            return

        logger.info(
            "Stopping translation queue (pending=%s)",
            self._queue.qsize(),
        )
        self._started = False

        for _ in self._workers:
            await self._queue.put(None)

        await asyncio.gather(*self._workers, return_exceptions=True)
        self._workers.clear()

    async def enqueue(
        self,
        job_callable: TranslationJobCallable,
        *,
        description: str
    ) -> Any:
        if not self._started:
            raise RuntimeError("Translation queue has not been started")

        loop = asyncio.get_running_loop()
        future: asyncio.Future = loop.create_future()
        job_id = str(uuid.uuid4())
        job_metadata = TranslationQueueJob(job_id=job_id, description=description)

        async with self._lock:
            self._jobs[job_id] = job_metadata

        await self._queue.put((job_id, job_callable, future, job_metadata))
        logger.info(
            "Enqueued translation job %s (%s). queue_length=%s",
            job_id,
            description,
            self._queue.qsize(),
        )

        return await future

    async def get_job_metadata(self, job_id: str) -> Optional[TranslationQueueJob]:
        async with self._lock:
            return self._jobs.get(job_id)

    async def _worker(self, index: int) -> None:
        logger.info("Translation worker %s started", index)
        while True:
            item = await self._queue.get()

            if item is None:
                self._queue.task_done()
                break

            job_id, job_callable, future, metadata = item

            if future.cancelled():
                logger.debug("Translation job %s cancelled before start", job_id)
                self._queue.task_done()
                continue

            metadata.started_at = datetime.utcnow()
            try:
                result = await job_callable()
            except Exception as exc:
                logger.error(
                    "Translation job %s failed: %s",
                    job_id,
                    str(exc),
                    exc_info=True,
                )
                if not future.done():
                    future.set_exception(exc)
            else:
                if not future.done():
                    future.set_result(result)
            finally:
                metadata.finished_at = datetime.utcnow()
                async with self._lock:
                    self._jobs.pop(job_id, None)
                self._queue.task_done()

        logger.info("Translation worker %s stopped", index)


_translation_queue: Optional[TranslationQueue] = None


def get_translation_queue(worker_count: int, maxsize: int) -> TranslationQueue:
    global _translation_queue
    if _translation_queue is None:
        _translation_queue = TranslationQueue(worker_count=worker_count, maxsize=maxsize)
    return _translation_queue
