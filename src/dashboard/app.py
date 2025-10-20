"""FastAPI dashboard for real-time research observability."""

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import asyncio
from typing import AsyncIterator
from pathlib import Path

from ..core.event_stream import get_stream_manager, EventStreamManager
from ..core.events import Event

app = FastAPI(
    title="Deep Research Agent Dashboard",
    description="Real-time observability for research pipeline",
    version="2.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Serve dashboard HTML."""
    html_path = Path(__file__).parent / "index.html"
    if html_path.exists():
        return HTMLResponse(html_path.read_text())
    return {"message": "Deep Research Agent Dashboard API"}


@app.get("/runs/{run_id}/events")
async def stream_events(run_id: str):
    """
    Stream events for a run via Server-Sent Events (SSE).

    Args:
        run_id: Run identifier

    Returns:
        SSE stream
    """

    async def event_generator() -> AsyncIterator[str]:
        """Generate SSE formatted events."""
        stream_manager = get_stream_manager(run_id)
        queue = stream_manager.subscribe()

        try:
            # Send initial connection event
            yield f"event: connected\ndata: {{'run_id': '{run_id}'}}\n\n"

            # Stream events
            async for event in stream_manager.iter_events(queue):
                # Format as SSE
                event_data = event.to_json()
                yield f"data: {event_data}\n\n"

                # Exit on run finished/error
                if event.event in ["run_finished", "run_error"]:
                    break

        except asyncio.CancelledError:
            pass
        finally:
            stream_manager.unsubscribe(queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        },
    )


@app.get("/runs/{run_id}/metrics")
async def get_metrics(run_id: str):
    """
    Get current metrics for a run.

    Args:
        run_id: Run identifier

    Returns:
        Metrics dictionary
    """
    try:
        stream_manager = get_stream_manager(run_id)
        return stream_manager.get_current_metrics()
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")


@app.get("/runs/{run_id}/history")
async def get_event_history(run_id: str, limit: int = 100):
    """
    Get event history for a run (from NDJSON file).

    Args:
        run_id: Run identifier
        limit: Maximum number of events to return

    Returns:
        List of events
    """
    events = EventStreamManager.load_events(run_id)

    # Return most recent events
    events = events[-limit:]

    return {
        "run_id": run_id,
        "event_count": len(events),
        "events": [event.to_dict() for event in events],
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "deep-research-dashboard"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
