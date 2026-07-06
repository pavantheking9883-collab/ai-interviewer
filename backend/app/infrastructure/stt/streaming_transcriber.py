"""
Streaming Transcriber - Component 4

Handles concurrent transcription of speech segments.
Manages queue, worker pool, and backpressure.
"""

import asyncio
import logging
from typing import Optional, Callable, List
from datetime import datetime
from dataclasses import dataclass, field

from app.infrastructure.audio.vad_segmenter import SpeechSegment

from .models import TranscriptionResult
from .speech_recognition import SpeechRecognitionService

logger = logging.getLogger(__name__)


@dataclass
class TranscriptionTask:
    """Single transcription task."""
    segment: SpeechSegment
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    retry_count: int = 0
    result: Optional[TranscriptionResult] = None


class TranscriptionQueue:
    """Thread-safe queue for transcription tasks."""

    def __init__(self, max_size: int = 1000):
        """Initialize queue."""
        self._queue: asyncio.Queue = asyncio.Queue(maxsize=max_size)
        self._stats = {"queued": 0, "processed": 0, "failed": 0}

    async def put(self, task: TranscriptionTask) -> None:
        """Add task to queue."""
        try:
            self._queue.put_nowait(task)
            self._stats["queued"] += 1
        except asyncio.QueueFull:
            raise RuntimeError("Transcription queue full")

    async def get(self) -> TranscriptionTask:
        """Get next task from queue."""
        return await self._queue.get()

    def size(self) -> int:
        """Get queue size."""
        return self._queue.qsize()

    def stats(self) -> dict:
        """Get statistics."""
        return self._stats.copy()


class StreamingTranscriber:
    """
    Manages concurrent transcription with worker pool.
    Handles ordering, retries, and backpressure.
    """

    def __init__(
        self,
        service: Optional[SpeechRecognitionService] = None,
        worker_count: int = 4,
        max_retries: int = 3,
    ):
        """Initialize transcriber."""
        self._service = service or SpeechRecognitionService()
        self._worker_count = worker_count
        self._max_retries = max_retries
        self._queue = TranscriptionQueue()
        self._workers: List[asyncio.Task] = []
        self._running = False
        self._results_callback: Optional[Callable] = None

    async def start(self) -> None:
        """Start transcriber and workers."""
        if self._running:
            return

        await self._service.initialize()

        self._running = True
        self._workers = []

        for i in range(self._worker_count):
            worker = asyncio.create_task(self._worker(i))
            self._workers.append(worker)

        logger.info(f"StreamingTranscriber started ({self._worker_count} workers)")

    async def stop(self) -> None:
        """Stop transcriber and workers gracefully."""
        self._running = False

        # Cancel workers
        for worker in self._workers:
            worker.cancel()

        # Wait for cancellation
        try:
            await asyncio.gather(*self._workers, return_exceptions=True)
        except asyncio.CancelledError:
            pass

        self._workers.clear()
        logger.info("StreamingTranscriber stopped")

    async def transcribe(
        self,
        segment: SpeechSegment,
        wait_result: bool = False,
    ) -> Optional[TranscriptionResult]:
        """
        Queue segment for transcription.

        Args:
            segment: Speech segment
            wait_result: If True, wait for result

        Returns:
            Result if wait_result=True, None otherwise
        """
        if not self._running:
            raise RuntimeError("Transcriber not running")

        task = TranscriptionTask(segment=segment)

        try:
            await self._queue.put(task)

            if wait_result:
                # Wait for result (poll-based)
                timeout = 30.0  # 30 second timeout
                start = asyncio.get_event_loop().time()

                while task.result is None:
                    if asyncio.get_event_loop().time() - start > timeout:
                        raise TimeoutError(f"Transcription timeout after {timeout}s")
                    await asyncio.sleep(0.1)

                return task.result

            return None

        except Exception as e:
            logger.error(f"Error queueing transcription: {e}")
            raise

    async def _worker(self, worker_id: int) -> None:
        """Worker coroutine for transcription."""
        logger.info(f"Worker {worker_id} started")

        try:
            while self._running:
                try:
                    # Get task from queue
                    task = await asyncio.wait_for(
                        self._queue.get(),
                        timeout=1.0,
                    )

                    task.started_at = datetime.now()

                    # Transcribe with retries
                    for attempt in range(self._max_retries):
                        try:
                            task.result = await self._service.recognize(task.segment)
                            task.completed_at = datetime.now()

                            if task.result.success:
                                break
                            elif not task.result.error.is_retryable:
                                break
                            else:
                                task.retry_count += 1
                                logger.warning(
                                    f"Retry {task.retry_count} for segment "
                                    f"{task.segment.segment_id}"
                                )

                        except Exception as e:
                            logger.error(f"Worker {worker_id} error: {e}")
                            if attempt < self._max_retries - 1:
                                await asyncio.sleep(1.0)  # Backoff

                    # Call callback if provided
                    if self._results_callback and task.result:
                        try:
                            if asyncio.iscoroutinefunction(self._results_callback):
                                await self._results_callback(task.result)
                            else:
                                self._results_callback(task.result)
                        except Exception as e:
                            logger.error(f"Callback error: {e}")

                    self._queue._stats["processed"] += 1

                except asyncio.TimeoutError:
                    continue
                except asyncio.CancelledError:
                    break
                except Exception as e:
                    logger.error(f"Worker {worker_id} unexpected error: {e}")

        finally:
            logger.info(f"Worker {worker_id} stopped")

    def set_results_callback(self, callback: Callable) -> None:
        """Set callback for completed transcriptions."""
        self._results_callback = callback

    def get_queue_status(self) -> dict:
        """Get queue status."""
        return {
            "queue_size": self._queue.size(),
            "worker_count": self._worker_count,
            "running": self._running,
            "stats": self._queue.stats(),
        }
