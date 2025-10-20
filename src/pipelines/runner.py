"""Runner for executing and resuming research workflows."""

import uuid
from typing import Any
from datetime import datetime
from pathlib import Path
from ..core.state import ResearchState
from ..core.logging import save_evidence, save_report, save_final_report, load_run_data, log_event, get_log_dir
from ..core.events import Event, EventType
from ..core.event_stream import get_stream_manager, close_stream_manager, EventStreamManager
from ..core.callbacks import ResearchEventHandler
from .graph import create_research_graph


async def run(
    topic: str, run_id: str | None = None, stream_manager: EventStreamManager | None = None
) -> dict[str, Any]:
    """
    Execute a research workflow on a given topic.

    Args:
        topic: Research topic or question
        run_id: Optional run ID (generated if not provided)
        stream_manager: Optional event stream manager (created if not provided)

    Returns:
        Dictionary with final state and results
    """
    # Generate or use provided run_id (UUID for internal tracking)
    if run_id is None:
        run_id = str(uuid.uuid4())

    # Generate timestamp-based directory name
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    run_dir_path = get_log_dir() / timestamp
    run_dir_path.mkdir(parents=True, exist_ok=True)
    run_dir = str(run_dir_path)

    # Get or create event stream manager (using timestamp as identifier)
    if stream_manager is None:
        stream_manager = get_stream_manager(timestamp)
        should_close_stream = True
    else:
        should_close_stream = False

    # Emit run started event
    await stream_manager.emit(
        Event(run_id=run_id, event=EventType.RUN_STARTED, meta={"topic": topic, "timestamp": timestamp})
    )

    log_event("research_start", {"topic": topic, "timestamp": timestamp}, run_id=run_id)

    # Create initial state as dictionary
    initial_state = {
        "topic": topic,
        "run_id": run_id,
        "run_dir": run_dir,  # Timestamp-based directory path
        "clarified_topic": None,
        "research_questions": [],
        "search_queries": [],
        "research_strategy": None,
        "evidence": [],
        "is_aligned": False,
        "report": None,
        "is_complete": False,
        "completeness_score": 0.0,
        "research_gaps": [],
        "iteration": 0,
        # Report Writer configuration
        "report_writer_revisit_links": True,
    }

    # Create callback handler
    event_handler = ResearchEventHandler(stream_manager)

    # Create and run graph
    graph = create_research_graph()

    try:
        # Execute the graph with callbacks and increased recursion limit
        # Default is 25, we increase to 50 to allow for 3 iterations of research
        final_state = await graph.ainvoke(
            initial_state,
            config={"recursion_limit": 50, "callbacks": [event_handler]},
        )

        # Save results to timestamp directory
        evidence = final_state.get("evidence", [])

        # Save evidence
        if evidence:
            evidence_path = run_dir_path / "evidence.jsonl"
            import json
            with open(evidence_path, "w") as f:
                for item in evidence:
                    f.write(json.dumps(item) + "\n")

        # Save intermediate report
        report = final_state.get("report")
        if report:
            report_path = run_dir_path / "report.md"
            with open(report_path, "w") as f:
                f.write(report)

        # Save final report if generated, or create placeholder
        final_report = final_state.get("final_report_markdown")
        final_report_path = run_dir_path / "final_report.md"

        if final_report:
            with open(final_report_path, "w") as f:
                f.write(final_report)
        else:
            # Create placeholder if final report wasn't generated
            with open(final_report_path, "w") as f:
                f.write("# Report Generation Incomplete\n\n")
                f.write("The final report was not generated for this run.\n\n")
                if not final_state.get("is_complete"):
                    f.write("Reason: Research did not reach completion threshold.\n")
                else:
                    f.write("Reason: Quality score did not meet threshold for report generation.\n")

        log_event(
            "research_complete",
            {
                "evidence_count": len(evidence),
                "is_complete": final_state.get("is_complete", False),
                "completeness_score": final_state.get("completeness_score", 0.0),
            },
            run_id=run_id,
        )

        # Emit run finished event
        await stream_manager.emit(
            Event(
                run_id=run_id,
                event=EventType.RUN_FINISHED,
                meta={
                    "evidence_count": len(evidence),
                    "is_complete": final_state.get("is_complete", False),
                    "completeness_score": final_state.get("completeness_score", 0.0),
                },
            )
        )

        result = {
            "run_id": run_id,
            "run_dir": run_dir,
            "timestamp": timestamp,
            "topic": final_state.get("topic", topic),
            "report": report,
            "final_report": final_report,
            "evidence_count": len(evidence),
            "is_complete": final_state.get("is_complete", False),
            "completeness_score": final_state.get("completeness_score", 0.0),
        }

        # Close stream if we created it
        if should_close_stream:
            close_stream_manager(timestamp)

        return result

    except Exception as e:
        # Emit error event
        await stream_manager.emit(
            Event(
                run_id=run_id,
                event=EventType.RUN_ERROR,
                meta={"error": str(e), "error_type": type(e).__name__},
            )
        )

        log_event("research_error", {"error": str(e)}, run_id=run_id)

        # Create error placeholder for final_report.md
        final_report_path = run_dir_path / "final_report.md"
        with open(final_report_path, "w") as f:
            f.write("# Report Generation Failed\n\n")
            f.write(f"An error occurred during research execution:\n\n")
            f.write(f"```\n{str(e)}\n```\n")

        # Close stream if we created it
        if should_close_stream:
            close_stream_manager(timestamp)

        raise


async def resume(run_id: str) -> dict[str, Any]:
    """
    Resume a previous research run from saved state.

    Args:
        run_id: Run ID to resume

    Returns:
        Dictionary with final state and results
    """
    # Get event stream manager
    stream_manager = get_stream_manager(run_id)

    # Emit resume event
    await stream_manager.emit(
        Event(run_id=run_id, event=EventType.RUN_RESUMED, meta={"resumed": True})
    )

    log_event("research_resume", {}, run_id=run_id)

    # Load previous run data
    run_data = load_run_data(run_id)

    if not run_data.get("evidence"):
        raise ValueError(f"No data found for run_id: {run_id}")

    # Reconstruct state from saved data
    # TODO: Implement proper state reconstruction
    # For now, start fresh but with same topic
    topic = run_data.get("events", [{}])[0].get("data", {}).get("topic", "")

    return await run(topic, run_id=run_id, stream_manager=stream_manager)


def run_sync(topic: str, run_id: str | None = None) -> dict[str, Any]:
    """
    Synchronous wrapper for run().

    Args:
        topic: Research topic
        run_id: Optional run ID

    Returns:
        Research results
    """
    import asyncio

    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    return loop.run_until_complete(run(topic, run_id))


def resume_sync(run_id: str) -> dict[str, Any]:
    """
    Synchronous wrapper for resume().

    Args:
        run_id: Run ID to resume

    Returns:
        Research results
    """
    import asyncio

    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    return loop.run_until_complete(resume(run_id))
