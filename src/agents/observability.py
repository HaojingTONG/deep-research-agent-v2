"""Observability agent - structured logging and monitoring."""

import json
from typing import Any
from datetime import datetime, timezone
from pathlib import Path


def log_agent_event(
    agent_name: str,
    event_type: str,
    metadata: dict[str, Any] | None = None,
    run_id: str | None = None,
):
    """
    Log a structured agent event in NDJSON format.

    Args:
        agent_name: Name of the agent (e.g., "clarify", "plan")
        event_type: Type of event (e.g., "start", "complete", "error")
        metadata: Additional event metadata
        run_id: Optional run ID for correlating events
    """
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "agent": agent_name,
        "event": event_type,
        "run_id": run_id,
        "metadata": metadata or {},
    }

    # TODO: Get log directory from config
    log_dir = Path("src/data/runs")
    log_dir.mkdir(parents=True, exist_ok=True)

    # Write to NDJSON audit log
    log_file = log_dir / "audit.ndjson"
    with open(log_file, "a") as f:
        f.write(json.dumps(event) + "\n")


def get_agent_metrics(run_id: str | None = None) -> dict[str, Any]:
    """
    Retrieve metrics for a specific run or all runs.

    Args:
        run_id: Optional run ID to filter by

    Returns:
        Aggregated metrics
    """
    log_file = Path("src/data/runs/audit.ndjson")
    if not log_file.exists():
        return {}

    events = []
    with open(log_file) as f:
        for line in f:
            event = json.loads(line)
            if run_id is None or event.get("run_id") == run_id:
                events.append(event)

    # Aggregate metrics
    metrics = {
        "total_events": len(events),
        "by_agent": {},
        "by_event_type": {},
    }

    for event in events:
        agent = event["agent"]
        event_type = event["event"]

        metrics["by_agent"][agent] = metrics["by_agent"].get(agent, 0) + 1
        metrics["by_event_type"][event_type] = metrics["by_event_type"].get(event_type, 0) + 1

    return metrics
