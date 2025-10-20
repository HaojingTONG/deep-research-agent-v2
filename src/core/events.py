"""Unified event schema and types for observability."""

from enum import Enum
from typing import Any, Literal
from datetime import datetime, timezone
from pydantic import BaseModel, Field
import hashlib
import json


class EventType(str, Enum):
    """Event types for the research pipeline."""

    # Run-level events
    RUN_STARTED = "run_started"
    RUN_FINISHED = "run_finished"
    RUN_RESUMED = "run_resumed"
    RUN_ERROR = "run_error"

    # Node-level events
    NODE_STARTED = "node_started"
    NODE_FINISHED = "node_finished"
    NODE_ERROR = "node_error"

    # Edge/transition events
    EDGE_PROGRESS = "edge_progress"

    # LLM events
    LLM_STARTED = "llm_started"
    LLM_TOKEN = "llm_token"
    LLM_COMPLETED = "llm_completed"

    # Metrics events
    METRICS_UPDATE = "metrics_update"


class NodeStatus(str, Enum):
    """Status of a node execution."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class LLMMetrics(BaseModel):
    """Metrics for LLM API calls."""

    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    model: str = ""


class Event(BaseModel):
    """Unified event schema for all pipeline events."""

    # Core fields
    ts: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    run_id: str
    event: EventType

    # Node context
    node: str | None = None
    state_digest: str | None = None

    # Timing
    elapsed_ms: float | None = None

    # Event-specific metadata
    meta: dict[str, Any] = Field(default_factory=dict)

    class Config:
        use_enum_values = True

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary with ISO timestamps."""
        data = self.model_dump()
        data["ts"] = self.ts.isoformat()
        return data

    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict())


def compute_state_digest(state: dict[str, Any]) -> str:
    """
    Compute a short hash digest of the state.

    Args:
        state: State dictionary

    Returns:
        12-character hex digest
    """
    # Extract key fields for digest
    key_fields = {
        "topic": state.get("topic", ""),
        "iteration": state.get("iteration", 0),
        "evidence_count": len(state.get("evidence", [])),
        "is_complete": state.get("is_complete", False),
    }

    state_str = json.dumps(key_fields, sort_keys=True)
    return hashlib.sha256(state_str.encode()).hexdigest()[:12]


# Cost estimates (USD per 1M tokens)
MODEL_COSTS = {
    "claude-sonnet-4-5-20250929": {"input": 3.0, "output": 15.0},
    "claude-3-5-sonnet-20241022": {"input": 3.0, "output": 15.0},
    "claude-3-5-haiku-20241022": {"input": 0.8, "output": 4.0},
}


def calculate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """
    Calculate cost in USD for an LLM call.

    Args:
        model: Model name
        input_tokens: Number of input tokens
        output_tokens: Number of output tokens

    Returns:
        Cost in USD
    """
    costs = MODEL_COSTS.get(model, {"input": 3.0, "output": 15.0})

    input_cost = (input_tokens / 1_000_000) * costs["input"]
    output_cost = (output_tokens / 1_000_000) * costs["output"]

    return input_cost + output_cost
