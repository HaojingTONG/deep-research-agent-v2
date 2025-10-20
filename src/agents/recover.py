"""Recover agent - handles errors and retries failed operations."""

from typing import Any
from tenacity import retry, stop_after_attempt, wait_exponential
from ..core.state import ResearchState
from ..agents.observability import log_agent_event


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=4, max=10),
    reraise=True,
)
async def retry_with_backoff(func, *args, **kwargs):
    """Retry a function with exponential backoff."""
    return await func(*args, **kwargs)


async def recover_node(state: dict) -> dict[str, Any]:
    """
    Handle errors and recover from failed operations.

    This node is typically called when other nodes fail. It:
    - Logs the error
    - Attempts recovery strategies
    - Updates state with error information
    - Decides whether to retry or skip

    Args:
        state: Current research state with error information

    Returns:
        Updated state with recovery actions
    """
    log_agent_event("recover", "start", {"error": state.get("last_error")})

    try:
        error_type = state.get("error_type")
        failed_node = state.get("failed_node")

        recovery_actions = []

        # Determine recovery strategy based on error type
        if error_type == "rate_limit":
            log_agent_event("recover", "rate_limit", {"node": failed_node})
            # Wait and retry
            recovery_actions.append("wait_and_retry")

        elif error_type == "network_error":
            log_agent_event("recover", "network_error", {"node": failed_node})
            # Skip failed URLs, continue with available data
            recovery_actions.append("skip_and_continue")

        elif error_type == "parsing_error":
            log_agent_event("recover", "parsing_error", {"node": failed_node})
            # Use fallback parsing method
            recovery_actions.append("use_fallback")

        else:
            log_agent_event("recover", "unknown_error", {"node": failed_node})
            # Log and continue
            recovery_actions.append("log_and_continue")

        log_agent_event("recover", "complete", {"actions": recovery_actions})

        return {
            "recovery_actions": recovery_actions,
            "should_retry": "wait_and_retry" in recovery_actions,
        }

    except Exception as e:
        log_agent_event("recover", "error", {"error": str(e)})
        # Recovery itself failed - escalate
        return {"should_retry": False, "recovery_failed": True}
