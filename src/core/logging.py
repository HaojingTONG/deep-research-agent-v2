"""Structured NDJSON logging for research runs."""

import json
import os
from pathlib import Path
from datetime import datetime, timezone
from typing import Any


def get_log_dir() -> Path:
    """Get the logging directory."""
    log_dir = Path(os.getenv("AUDIT_LOG_DIR", "src/data/runs"))
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir


def log_event(
    event_type: str,
    data: dict[str, Any],
    run_id: str | None = None,
    log_file: str = "audit.ndjson",
):
    """
    Log a structured event in NDJSON format.

    Args:
        event_type: Type of event (e.g., "search", "fetch", "score")
        data: Event data
        run_id: Optional run identifier
        log_file: Log file name
    """
    log_dir = get_log_dir()
    log_path = log_dir / log_file

    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": event_type,
        "run_id": run_id,
        "data": data,
    }

    with open(log_path, "a") as f:
        f.write(json.dumps(event) + "\n")


def save_evidence(evidence: list[dict], run_id: str):
    """
    Save evidence to a JSONL file.

    Args:
        evidence: List of evidence items
        run_id: Run identifier
    """
    log_dir = get_log_dir()
    evidence_path = log_dir / f"{run_id}_evidence.jsonl"

    with open(evidence_path, "w") as f:
        for item in evidence:
            f.write(json.dumps(item) + "\n")


def save_report(report: str, run_id: str):
    """
    Save generated report to a markdown file.

    Args:
        report: Report content
        run_id: Run identifier
    """
    log_dir = get_log_dir()
    report_path = log_dir / f"{run_id}_report.md"

    with open(report_path, "w") as f:
        f.write(report)


def save_final_report(report: str, run_id: str):
    """
    Save final academic-style report to a markdown file.

    Args:
        report: Final report content
        run_id: Run identifier
    """
    log_dir = get_log_dir()

    # Create run-specific directory if it doesn't exist
    run_dir = log_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    # Always save to run-specific directory
    report_path = run_dir / "final_report.md"

    with open(report_path, "w") as f:
        f.write(report)


def load_run_data(run_id: str) -> dict[str, Any]:
    """
    Load all data for a specific run.

    Args:
        run_id: Run identifier

    Returns:
        Dictionary with evidence, report, and events
    """
    log_dir = get_log_dir()

    data = {"run_id": run_id, "evidence": [], "report": None, "events": []}

    # Load evidence
    evidence_path = log_dir / f"{run_id}_evidence.jsonl"
    if evidence_path.exists():
        with open(evidence_path) as f:
            data["evidence"] = [json.loads(line) for line in f]

    # Load report
    report_path = log_dir / f"{run_id}_report.md"
    if report_path.exists():
        with open(report_path) as f:
            data["report"] = f.read()

    # Load events
    audit_path = log_dir / "audit.ndjson"
    if audit_path.exists():
        with open(audit_path) as f:
            for line in f:
                event = json.loads(line)
                if event.get("run_id") == run_id:
                    data["events"].append(event)

    return data
