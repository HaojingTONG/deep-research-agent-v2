"""Live terminal UI for research pipeline using rich."""

import asyncio
from datetime import datetime, timezone
from typing import Any
from rich.console import Console, Group
from rich.live import Live
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn
from rich.text import Text
from rich.layout import Layout
from ..core.events import Event, EventType, NodeStatus
from ..core.event_stream import EventStreamManager


class LiveResearchDisplay:
    """
    Live terminal display for research pipeline.

    Shows:
    - Current node/agent and status
    - Elapsed time per node
    - Token usage and cost
    - LLM output streaming
    - Overall progress
    """

    def __init__(self, console: Console | None = None):
        """
        Initialize live display.

        Args:
            console: Rich console (created if not provided)
        """
        self.console = console or Console()

        # Track node states
        self.nodes: dict[str, dict[str, Any]] = {}
        self.current_node: str | None = None

        # Track metrics
        self.metrics = {
            "total_tokens": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "total_cost_usd": 0.0,
            "nodes_completed": 0,
            "nodes_failed": 0,
        }

        # LLM token buffer for streaming display
        self.llm_tokens: list[str] = []
        self.max_token_display = 500  # characters

        # Overall state
        self.run_id: str = ""
        self.topic: str = ""
        self.start_time: datetime | None = None
        self.is_finished: bool = False
        self.error_message: str | None = None

    def _create_header(self) -> Panel:
        """Create header panel with run info."""
        elapsed = ""
        if self.start_time:
            delta = (datetime.now(timezone.utc) - self.start_time).total_seconds()
            minutes = int(delta // 60)
            seconds = int(delta % 60)
            elapsed = f"{minutes}m {seconds}s"

        status_emoji = "🔄" if not self.is_finished else ("✅" if not self.error_message else "❌")
        status_text = (
            "Running"
            if not self.is_finished
            else ("Complete" if not self.error_message else "Failed")
        )

        header_text = f"""
[bold cyan]Topic:[/bold cyan] {self.topic}
[bold cyan]Run ID:[/bold cyan] {self.run_id[:8]}...
[bold cyan]Status:[/bold cyan] {status_emoji} {status_text}
[bold cyan]Elapsed:[/bold cyan] {elapsed}
        """.strip()

        return Panel(header_text, title="[bold]Deep Research Agent[/bold]", border_style="cyan")

    def _create_nodes_table(self) -> Table:
        """Create table showing node execution status."""
        table = Table(title="Pipeline Nodes", expand=True, show_header=True, header_style="bold cyan")

        table.add_column("Node", style="cyan", width=15)
        table.add_column("Status", width=12)
        table.add_column("Started", width=10)
        table.add_column("Elapsed", width=10, justify="right")
        table.add_column("Tokens", width=10, justify="right")
        table.add_column("Errors", width=8, justify="right")

        for node_name, node_data in self.nodes.items():
            status = node_data.get("status", NodeStatus.PENDING)

            # Status with emoji
            status_display = {
                NodeStatus.PENDING: "⏸️  Pending",
                NodeStatus.RUNNING: "▶️  Running",
                NodeStatus.COMPLETED: "✅ Complete",
                NodeStatus.FAILED: "❌ Failed",
            }.get(status, str(status))

            # Elapsed time
            elapsed = ""
            if node_data.get("duration_ms"):
                ms = node_data["duration_ms"]
                elapsed = f"{ms / 1000:.1f}s"
            elif status == NodeStatus.RUNNING and node_data.get("started_at"):
                delta = (datetime.now(timezone.utc) - node_data["started_at"]).total_seconds()
                elapsed = f"{delta:.1f}s"

            # Started time
            started = ""
            if node_data.get("started_at"):
                started = node_data["started_at"].strftime("%H:%M:%S")

            # Tokens
            tokens = str(node_data.get("tokens", ""))

            # Errors
            errors = str(node_data.get("errors", ""))

            # Highlight current node
            style = "bold yellow" if node_name == self.current_node else None

            table.add_row(node_name, status_display, started, elapsed, tokens, errors, style=style)

        return table

    def _create_metrics_panel(self) -> Panel:
        """Create metrics panel."""
        metrics_text = f"""
[cyan]Total Tokens:[/cyan] {self.metrics['total_tokens']:,}
[cyan]Input:[/cyan] {self.metrics['input_tokens']:,} | [cyan]Output:[/cyan] {self.metrics['output_tokens']:,}
[cyan]Cost:[/cyan] ${self.metrics['total_cost_usd']:.4f}
[cyan]Completed:[/cyan] {self.metrics['nodes_completed']} | [cyan]Failed:[/cyan] {self.metrics['nodes_failed']}
        """.strip()

        return Panel(metrics_text, title="[bold]Metrics[/bold]", border_style="green")

    def _create_llm_output_panel(self) -> Panel:
        """Create panel showing recent LLM token output."""
        if not self.llm_tokens:
            content = Text("(Waiting for LLM output...)", style="dim")
        else:
            # Show last N characters
            full_text = "".join(self.llm_tokens)
            if len(full_text) > self.max_token_display:
                display_text = "..." + full_text[-self.max_token_display :]
            else:
                display_text = full_text

            content = Text(display_text)

        return Panel(content, title="[bold]LLM Output Stream[/bold]", border_style="blue")

    def create_display(self) -> Group:
        """Create the full display layout."""
        components = [
            self._create_header(),
            self._create_nodes_table(),
            self._create_metrics_panel(),
            self._create_llm_output_panel(),
        ]

        if self.error_message:
            error_panel = Panel(
                f"[bold red]{self.error_message}[/bold red]",
                title="[bold]Error[/bold]",
                border_style="red",
            )
            components.insert(2, error_panel)

        return Group(*components)

    def handle_event(self, event: Event):
        """
        Handle an incoming event and update display.

        Args:
            event: Event to process
        """
        if event.event == EventType.RUN_STARTED:
            self.run_id = event.run_id
            self.topic = event.meta.get("topic", "")
            self.start_time = event.ts

        elif event.event == EventType.RUN_FINISHED:
            self.is_finished = True

        elif event.event == EventType.RUN_ERROR:
            self.is_finished = True
            self.error_message = event.meta.get("error", "Unknown error")

        elif event.event == EventType.NODE_STARTED:
            node_name = event.node or "unknown"
            self.current_node = node_name
            if node_name not in self.nodes:
                self.nodes[node_name] = {
                    "status": NodeStatus.RUNNING,
                    "started_at": event.ts,
                    "tokens": 0,
                    "errors": 0,
                }
            else:
                self.nodes[node_name]["status"] = NodeStatus.RUNNING
                self.nodes[node_name]["started_at"] = event.ts

        elif event.event == EventType.NODE_FINISHED:
            node_name = event.node or "unknown"
            if node_name in self.nodes:
                self.nodes[node_name]["status"] = NodeStatus.COMPLETED
                self.nodes[node_name]["duration_ms"] = event.meta.get("duration_ms")

        elif event.event == EventType.NODE_ERROR:
            node_name = event.node or self.current_node or "unknown"
            if node_name in self.nodes:
                self.nodes[node_name]["status"] = NodeStatus.FAILED
                self.nodes[node_name]["errors"] = self.nodes[node_name].get("errors", 0) + 1

        elif event.event == EventType.LLM_TOKEN:
            token = event.meta.get("token", "")
            self.llm_tokens.append(token)

        elif event.event == EventType.LLM_COMPLETED:
            # Update token count for current node
            if self.current_node and self.current_node in self.nodes:
                input_tokens = event.meta.get("input_tokens", 0)
                output_tokens = event.meta.get("output_tokens", 0)
                self.nodes[self.current_node]["tokens"] = (
                    self.nodes[self.current_node].get("tokens", 0) + input_tokens + output_tokens
                )

        elif event.event == EventType.METRICS_UPDATE:
            self.metrics.update(event.meta)

    async def run_async(self, stream_manager: EventStreamManager):
        """
        Run the live display, consuming events from stream manager.

        Args:
            stream_manager: Event stream manager to subscribe to
        """
        # Subscribe to events
        queue = stream_manager.subscribe()

        with Live(self.create_display(), console=self.console, refresh_per_second=4) as live:
            try:
                async for event in stream_manager.iter_events(queue):
                    self.handle_event(event)
                    live.update(self.create_display())

                    # Exit when finished
                    if self.is_finished:
                        break
            except asyncio.CancelledError:
                pass
            finally:
                stream_manager.unsubscribe(queue)

        # Show final state briefly
        self.console.print("\n")
        self.console.print(self._create_header())
        self.console.print(self._create_nodes_table())
        self.console.print(self._create_metrics_panel())
