"""Synthesize agent - generates comprehensive reports using Jinja2 templates."""

from typing import Any
from datetime import datetime, timezone
from ..core.jinja_env import get_template
from ..agents.observability import log_agent_event


async def synthesize_node(state: dict) -> dict[str, Any]:
    """
    Generate a comprehensive research report from aligned evidence.

    Args:
        state: Current research state with aligned evidence

    Returns:
        Updated state with generated report
    """
    evidence = state.get("evidence", [])
    log_agent_event("synthesize", "start", {"evidence_count": len(evidence)})

    try:
        template = get_template("report.md.j2")

        # Prepare data for template
        report_data = {
            "topic": state.get("clarified_topic", state.get("topic", "")),
            "original_topic": state.get("topic", ""),
            "questions": state.get("research_questions", []),
            "evidence": evidence,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "total_sources": len(evidence),
            "avg_score": sum(e.get("score", 0) for e in evidence) / len(evidence)
            if evidence
            else 0,
        }

        # Render report
        report = template.render(**report_data)

        log_agent_event("synthesize", "complete", {"report_length": len(report)})

        return {"report": report}

    except Exception as e:
        log_agent_event("synthesize", "error", {"error": str(e)})
        raise
