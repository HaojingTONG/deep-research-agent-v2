"""LangGraph callbacks for event streaming."""

from typing import Any
from datetime import datetime, timezone
from langchain_core.callbacks import AsyncCallbackHandler
from .events import Event, EventType, compute_state_digest
from .event_stream import EventStreamManager


class ResearchEventHandler(AsyncCallbackHandler):
    """
    Callback handler for LangGraph events.

    Captures node starts/ends, errors, and LLM calls.
    """

    def __init__(self, stream_manager: EventStreamManager):
        """
        Initialize callback handler.

        Args:
            stream_manager: Event stream manager
        """
        super().__init__()
        self.stream_manager = stream_manager
        self.node_start_times: dict[str, datetime] = {}

    async def on_chain_start(
        self,
        serialized: dict[str, Any],
        inputs: dict[str, Any],
        *,
        run_id: Any,
        parent_run_id: Any = None,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> None:
        """Called when a chain (node) starts."""
        # Extract node name from tags or metadata
        node_name = None
        if tags:
            for tag in tags:
                if tag.startswith("node:"):
                    node_name = tag.replace("node:", "")
                    break

        if not node_name and metadata:
            node_name = metadata.get("langgraph_node")

        if node_name:
            self.node_start_times[str(run_id)] = datetime.now(timezone.utc)

            event = Event(
                run_id=self.stream_manager.run_id,
                event=EventType.NODE_STARTED,
                node=node_name,
                state_digest=compute_state_digest(inputs) if inputs else None,
                meta={"node_run_id": str(run_id)},
            )
            await self.stream_manager.emit(event)

    async def on_chain_end(
        self,
        outputs: dict[str, Any],
        *,
        run_id: Any,
        parent_run_id: Any = None,
        **kwargs: Any,
    ) -> None:
        """Called when a chain (node) ends."""
        run_id_str = str(run_id)
        start_time = self.node_start_times.pop(run_id_str, None)

        duration_ms = None
        if start_time:
            duration_ms = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000

        # Try to get node name from outputs or kwargs
        node_name = None
        if isinstance(outputs, dict):
            # LangGraph may include metadata
            node_name = outputs.get("__langgraph_node__")

        event = Event(
            run_id=self.stream_manager.run_id,
            event=EventType.NODE_FINISHED,
            node=node_name,
            state_digest=compute_state_digest(outputs) if isinstance(outputs, dict) else None,
            meta={"node_run_id": run_id_str, "duration_ms": duration_ms},
        )
        await self.stream_manager.emit(event)

        # Update metrics
        await self.stream_manager.emit_metrics_update()

    async def on_chain_error(
        self,
        error: BaseException,
        *,
        run_id: Any,
        parent_run_id: Any = None,
        **kwargs: Any,
    ) -> None:
        """Called when a chain (node) errors."""
        run_id_str = str(run_id)
        self.node_start_times.pop(run_id_str, None)

        event = Event(
            run_id=self.stream_manager.run_id,
            event=EventType.NODE_ERROR,
            meta={"node_run_id": run_id_str, "error": str(error), "error_type": type(error).__name__},
        )
        await self.stream_manager.emit(event)

    async def on_llm_start(
        self,
        serialized: dict[str, Any],
        prompts: list[str],
        *,
        run_id: Any,
        parent_run_id: Any = None,
        **kwargs: Any,
    ) -> None:
        """Called when LLM starts."""
        model = serialized.get("kwargs", {}).get("model", "unknown")

        event = Event(
            run_id=self.stream_manager.run_id,
            event=EventType.LLM_STARTED,
            meta={
                "llm_run_id": str(run_id),
                "model": model,
                "prompt_count": len(prompts),
            },
        )
        await self.stream_manager.emit(event)

    async def on_llm_end(
        self,
        response: Any,
        *,
        run_id: Any,
        parent_run_id: Any = None,
        **kwargs: Any,
    ) -> None:
        """Called when LLM ends."""
        # Extract token usage from response
        usage = {}
        if hasattr(response, "llm_output") and response.llm_output:
            token_usage = response.llm_output.get("token_usage", {})
            usage = {
                "input_tokens": token_usage.get("prompt_tokens", 0),
                "output_tokens": token_usage.get("completion_tokens", 0),
            }

        # Calculate cost
        from .events import calculate_cost

        model = kwargs.get("invocation_params", {}).get("model", "unknown")
        cost_usd = 0.0
        if usage.get("input_tokens") and usage.get("output_tokens"):
            cost_usd = calculate_cost(model, usage["input_tokens"], usage["output_tokens"])

        event = Event(
            run_id=self.stream_manager.run_id,
            event=EventType.LLM_COMPLETED,
            meta={
                "llm_run_id": str(run_id),
                "model": model,
                "input_tokens": usage.get("input_tokens", 0),
                "output_tokens": usage.get("output_tokens", 0),
                "cost_usd": cost_usd,
            },
        )
        await self.stream_manager.emit(event)

    async def on_llm_error(
        self,
        error: BaseException,
        *,
        run_id: Any,
        parent_run_id: Any = None,
        **kwargs: Any,
    ) -> None:
        """Called when LLM errors."""
        event = Event(
            run_id=self.stream_manager.run_id,
            event=EventType.NODE_ERROR,
            meta={
                "llm_run_id": str(run_id),
                "error": str(error),
                "error_type": type(error).__name__,
                "component": "llm",
            },
        )
        await self.stream_manager.emit(event)
