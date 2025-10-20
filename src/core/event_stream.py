"""Event stream manager for real-time observability."""

import asyncio
from pathlib import Path
from typing import AsyncIterator, Callable
from datetime import datetime, timezone
from .events import Event, EventType
from .logging import get_log_dir


class EventStreamManager:
    """
    Manages event streaming to multiple outputs:
    - NDJSON file for persistence
    - In-memory asyncio.Queue for real-time SSE
    """

    def __init__(self, run_id: str):
        """
        Initialize event stream manager.

        Args:
            run_id: Unique run identifier
        """
        self.run_id = run_id
        self.start_time = datetime.now(timezone.utc)

        # Create run-specific directory
        self.run_dir = get_log_dir() / run_id
        self.run_dir.mkdir(parents=True, exist_ok=True)

        # Event stream file
        self.stream_file = self.run_dir / "stream.ndjson"

        # In-memory queue for SSE
        self._queues: list[asyncio.Queue] = []

        # Lock for thread-safe writes
        self._lock = asyncio.Lock()

        # Metrics tracking
        self.metrics = {
            "total_tokens": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "total_cost_usd": 0.0,
            "nodes_completed": 0,
            "nodes_failed": 0,
        }

    async def emit(self, event: Event):
        """
        Emit an event to all outputs.

        Args:
            event: Event to emit
        """
        # Calculate elapsed time
        if event.elapsed_ms is None:
            elapsed = (datetime.now(timezone.utc) - self.start_time).total_seconds() * 1000
            event.elapsed_ms = elapsed

        # Update metrics based on event type
        await self._update_metrics(event)

        async with self._lock:
            # Ensure directory exists before writing (handle race conditions)
            self.run_dir.mkdir(parents=True, exist_ok=True)

            # Write to NDJSON file
            with open(self.stream_file, "a") as f:
                f.write(event.to_json() + "\n")

            # Push to all active queues
            for queue in self._queues:
                try:
                    queue.put_nowait(event)
                except asyncio.QueueFull:
                    # Skip if queue is full (client too slow)
                    pass

    async def _update_metrics(self, event: Event):
        """Update internal metrics based on event."""
        if event.event == EventType.NODE_FINISHED:
            self.metrics["nodes_completed"] += 1

        elif event.event == EventType.NODE_ERROR:
            self.metrics["nodes_failed"] += 1

        elif event.event == EventType.LLM_COMPLETED:
            meta = event.meta
            self.metrics["input_tokens"] += meta.get("input_tokens", 0)
            self.metrics["output_tokens"] += meta.get("output_tokens", 0)
            self.metrics["total_tokens"] += meta.get("input_tokens", 0) + meta.get(
                "output_tokens", 0
            )
            self.metrics["total_cost_usd"] += meta.get("cost_usd", 0.0)

    def subscribe(self) -> asyncio.Queue:
        """
        Subscribe to event stream.

        Returns:
            Queue that will receive events
        """
        queue = asyncio.Queue(maxsize=100)
        self._queues.append(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue):
        """
        Unsubscribe from event stream.

        Args:
            queue: Queue to remove
        """
        if queue in self._queues:
            self._queues.remove(queue)

    async def iter_events(self, queue: asyncio.Queue) -> AsyncIterator[Event]:
        """
        Async iterator over events from a queue.

        Args:
            queue: Subscribed queue

        Yields:
            Events as they arrive
        """
        try:
            while True:
                event = await queue.get()
                yield event
        finally:
            self.unsubscribe(queue)

    def get_current_metrics(self) -> dict:
        """
        Get current metrics snapshot.

        Returns:
            Dictionary of current metrics
        """
        return self.metrics.copy()

    async def emit_metrics_update(self):
        """Emit a metrics update event."""
        event = Event(
            run_id=self.run_id,
            event=EventType.METRICS_UPDATE,
            meta=self.get_current_metrics(),
        )
        await self.emit(event)

    @classmethod
    def load_events(cls, run_id: str) -> list[Event]:
        """
        Load all events from a previous run.

        Args:
            run_id: Run identifier

        Returns:
            List of events
        """
        stream_file = get_log_dir() / run_id / "stream.ndjson"
        if not stream_file.exists():
            return []

        events = []
        with open(stream_file) as f:
            for line in f:
                try:
                    import json

                    data = json.loads(line)
                    events.append(Event(**data))
                except Exception:
                    continue

        return events


# Global registry of active event streams
_active_streams: dict[str, EventStreamManager] = {}


def get_stream_manager(run_id: str) -> EventStreamManager:
    """
    Get or create an event stream manager for a run.

    Args:
        run_id: Run identifier

    Returns:
        EventStreamManager instance
    """
    if run_id not in _active_streams:
        _active_streams[run_id] = EventStreamManager(run_id)
    return _active_streams[run_id]


def close_stream_manager(run_id: str):
    """
    Close and remove a stream manager.

    Args:
        run_id: Run identifier
    """
    if run_id in _active_streams:
        del _active_streams[run_id]
