"""Tests for event system and observability."""

import pytest
import asyncio
from datetime import datetime, timezone
from pathlib import Path
import json
import tempfile
import shutil

from src.core.events import Event, EventType, NodeStatus, compute_state_digest, calculate_cost
from src.core.event_stream import EventStreamManager


class TestEventSchema:
    """Test event schema and utilities."""

    def test_event_creation(self):
        """Test creating an event."""
        event = Event(
            run_id="test-123",
            event=EventType.NODE_STARTED,
            node="clarify",
            meta={"test": "data"},
        )

        assert event.run_id == "test-123"
        assert event.event == EventType.NODE_STARTED
        assert event.node == "clarify"
        assert event.meta["test"] == "data"
        assert isinstance(event.ts, datetime)

    def test_event_serialization(self):
        """Test event to_dict and to_json."""
        event = Event(
            run_id="test-123", event=EventType.RUN_STARTED, meta={"topic": "quantum"}
        )

        # Test to_dict
        data = event.to_dict()
        assert data["run_id"] == "test-123"
        assert data["event"] == "run_started"
        assert isinstance(data["ts"], str)

        # Test to_json
        json_str = event.to_json()
        parsed = json.loads(json_str)
        assert parsed["run_id"] == "test-123"

    def test_compute_state_digest(self):
        """Test state digest computation."""
        state1 = {"topic": "test", "iteration": 0, "evidence": [], "is_complete": False}

        state2 = {"topic": "test", "iteration": 0, "evidence": [], "is_complete": False}

        # Same state should produce same digest
        digest1 = compute_state_digest(state1)
        digest2 = compute_state_digest(state2)
        assert digest1 == digest2
        assert len(digest1) == 12

        # Different state should produce different digest
        state3 = {**state1, "iteration": 1}
        digest3 = compute_state_digest(state3)
        assert digest3 != digest1

    def test_calculate_cost(self):
        """Test cost calculation."""
        # Claude Sonnet 4.5: $3/1M input, $15/1M output
        cost = calculate_cost("claude-sonnet-4-5-20250929", 1000, 500)

        # Expected: (1000/1M * $3) + (500/1M * $15)
        # = 0.003 + 0.0075 = 0.0105
        assert abs(cost - 0.0105) < 0.0001

        # Haiku should be cheaper
        cost_haiku = calculate_cost("claude-3-5-haiku-20241022", 1000, 500)
        assert cost_haiku < cost


@pytest.mark.asyncio
class TestEventStreamManager:
    """Test event stream manager."""

    @pytest.fixture
    async def stream_manager(self):
        """Create a temporary stream manager."""
        # Use temp directory
        temp_dir = Path(tempfile.mkdtemp())
        run_id = "test-run-123"

        # Temporarily override get_log_dir
        import src.core.logging as logging_module

        original_get_log_dir = logging_module.get_log_dir
        logging_module.get_log_dir = lambda: temp_dir

        manager = EventStreamManager(run_id)

        yield manager

        # Cleanup
        logging_module.get_log_dir = original_get_log_dir
        shutil.rmtree(temp_dir)

    async def test_emit_event(self, stream_manager):
        """Test emitting an event."""
        event = Event(
            run_id=stream_manager.run_id,
            event=EventType.NODE_STARTED,
            node="test_node",
        )

        await stream_manager.emit(event)

        # Check that event was written to file
        assert stream_manager.stream_file.exists()

        # Read and verify
        with open(stream_manager.stream_file) as f:
            line = f.readline()
            data = json.loads(line)
            assert data["node"] == "test_node"

    async def test_subscribe_and_emit(self, stream_manager):
        """Test subscribing to events."""
        queue = stream_manager.subscribe()

        # Emit an event
        event = Event(
            run_id=stream_manager.run_id, event=EventType.RUN_STARTED, meta={"topic": "test"}
        )

        await stream_manager.emit(event)

        # Receive from queue
        received = await asyncio.wait_for(queue.get(), timeout=1.0)
        assert received.event == EventType.RUN_STARTED
        assert received.meta["topic"] == "test"

        stream_manager.unsubscribe(queue)

    async def test_metrics_update(self, stream_manager):
        """Test metrics tracking."""
        # Emit node finished event
        await stream_manager.emit(
            Event(run_id=stream_manager.run_id, event=EventType.NODE_FINISHED, node="test")
        )

        metrics = stream_manager.get_current_metrics()
        assert metrics["nodes_completed"] == 1

        # Emit LLM completed event
        await stream_manager.emit(
            Event(
                run_id=stream_manager.run_id,
                event=EventType.LLM_COMPLETED,
                meta={"input_tokens": 1000, "output_tokens": 500, "cost_usd": 0.01},
            )
        )

        metrics = stream_manager.get_current_metrics()
        assert metrics["total_tokens"] == 1500
        assert metrics["input_tokens"] == 1000
        assert metrics["output_tokens"] == 500
        assert metrics["total_cost_usd"] == 0.01

    async def test_event_sequence(self, stream_manager):
        """Test a complete event sequence."""
        # Record starting line count
        initial_lines = 0
        if stream_manager.stream_file.exists():
            with open(stream_manager.stream_file) as f:
                initial_lines = len(f.readlines())

        events = [
            Event(run_id=stream_manager.run_id, event=EventType.RUN_STARTED, meta={"topic": "AI"}),
            Event(run_id=stream_manager.run_id, event=EventType.NODE_STARTED, node="clarify"),
            Event(run_id=stream_manager.run_id, event=EventType.NODE_FINISHED, node="clarify"),
            Event(run_id=stream_manager.run_id, event=EventType.NODE_STARTED, node="plan"),
            Event(
                run_id=stream_manager.run_id,
                event=EventType.NODE_ERROR,
                node="plan",
                meta={"error": "test error"},
            ),
            Event(run_id=stream_manager.run_id, event=EventType.RUN_ERROR),
        ]

        for event in events:
            await stream_manager.emit(event)

        # Verify metrics
        metrics = stream_manager.get_current_metrics()
        assert metrics["nodes_completed"] >= 1
        assert metrics["nodes_failed"] >= 1

        # Verify events written (should have added 6 new lines)
        with open(stream_manager.stream_file) as f:
            lines = f.readlines()
            assert len(lines) >= initial_lines + 6

    async def test_multiple_subscribers(self, stream_manager):
        """Test multiple subscribers receiving the same events."""
        queue1 = stream_manager.subscribe()
        queue2 = stream_manager.subscribe()

        event = Event(run_id=stream_manager.run_id, event=EventType.NODE_STARTED, node="test")

        await stream_manager.emit(event)

        # Both queues should receive the event
        received1 = await asyncio.wait_for(queue1.get(), timeout=1.0)
        received2 = await asyncio.wait_for(queue2.get(), timeout=1.0)

        assert received1.node == "test"
        assert received2.node == "test"

        stream_manager.unsubscribe(queue1)
        stream_manager.unsubscribe(queue2)


def test_node_status_enum():
    """Test NodeStatus enum."""
    assert NodeStatus.PENDING == "pending"
    assert NodeStatus.RUNNING == "running"
    assert NodeStatus.COMPLETED == "completed"
    assert NodeStatus.FAILED == "failed"


def test_event_type_enum():
    """Test EventType enum."""
    assert EventType.RUN_STARTED == "run_started"
    assert EventType.NODE_STARTED == "node_started"
    assert EventType.LLM_TOKEN == "llm_token"
    assert EventType.METRICS_UPDATE == "metrics_update"
