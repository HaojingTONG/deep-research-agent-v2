"""Route agent - dynamically selects appropriate models for tasks."""

from typing import Any, Literal
from ..core.state import ResearchState
from ..agents.observability import log_agent_event


ModelTier = Literal["fast", "balanced", "advanced"]


def route_node(state: dict) -> str:
    """
    Determine the next node to execute based on current state.

    This function acts as a conditional edge in the LangGraph,
    routing to different nodes based on state conditions.

    Args:
        state: Current research state

    Returns:
        Name of the next node to execute
    """
    # Route based on research stage
    if not state.get("clarified_topic"):
        log_agent_event("route", "decision", {"next": "clarify"})
        return "clarify"

    if not state.get("search_queries"):
        log_agent_event("route", "decision", {"next": "plan"})
        return "plan"

    if not state.get("evidence"):
        log_agent_event("route", "decision", {"next": "acquire"})
        return "acquire"

    evidence = state.get("evidence", [])
    if evidence and not all(e.get("score") is not None for e in evidence):
        log_agent_event("route", "decision", {"next": "score"})
        return "score"

    if not state.get("is_aligned"):
        log_agent_event("route", "decision", {"next": "align"})
        return "align"

    if not state.get("report"):
        log_agent_event("route", "decision", {"next": "synthesize"})
        return "synthesize"

    if not state.get("is_complete"):
        log_agent_event("route", "decision", {"next": "evaluate"})
        return "evaluate"

    # Check if we need more research
    if state.get("research_gaps") and state.get("iteration", 0) < 3:
        log_agent_event("route", "decision", {"next": "plan", "reason": "research_gaps"})
        return "plan"

    # Research complete
    log_agent_event("route", "decision", {"next": "END"})
    return "END"


def select_model_tier(task_complexity: str, state: dict) -> ModelTier:
    """
    Select appropriate model tier based on task complexity.

    Args:
        task_complexity: "simple", "moderate", or "complex"
        state: Current research state for context

    Returns:
        Model tier to use
    """
    if task_complexity == "simple":
        return "fast"
    elif task_complexity == "complex":
        return "advanced"
    else:
        return "balanced"
