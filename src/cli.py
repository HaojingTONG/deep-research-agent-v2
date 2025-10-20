"""Command-line interface for the Deep Research Agent."""

import sys
import os
from pathlib import Path
from typing import Optional
import argparse
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich.markdown import Markdown

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.pipelines.runner import run_sync, resume_sync, run
from src.core.cache import clear_cache, get_cache_stats
from src.core.event_stream import get_stream_manager
from src.ui.live_display import LiveResearchDisplay


console = Console()


def cmd_run(args):
    """Execute a research query."""
    topic = args.topic

    # Use live mode if requested
    if args.live:
        cmd_run_live(args)
        return

    console.print(Panel(f"[bold cyan]Research Topic:[/bold cyan] {topic}"))

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Running research...", total=None)

        try:
            result = run_sync(topic, run_id=args.run_id)

            progress.update(task, completed=True)

            # Display results
            console.print("\n[bold green]✅ Run completed![/bold green]\n")
            console.print(f"[cyan]Timestamp:[/cyan] {result.get('timestamp', 'N/A')}")
            console.print(f"[cyan]📁 Output folder:[/cyan] {result.get('run_dir', 'N/A')}")
            console.print(f"[cyan]Evidence Count:[/cyan] {result['evidence_count']}")
            console.print(
                f"[cyan]Completeness:[/cyan] {result['completeness_score']:.1%}"
            )

            # Display final report if generated (preferred), otherwise show regular report
            display_report = result.get("final_report") or result.get("report")

            if display_report:
                report_type = "Final Report" if result.get("final_report") else "Report"
                console.print(f"\n[bold]{report_type}:[/bold]\n")
                md = Markdown(display_report)
                console.print(md)

                # Save to file if requested
                if args.output:
                    output_path = Path(args.output)
                    output_path.write_text(display_report)
                    console.print(f"\n[green]Report saved to:[/green] {output_path}")

        except Exception as e:
            progress.stop()
            console.print(f"[bold red]Error:[/bold red] {e}")
            sys.exit(1)


def cmd_run_live(args):
    """Execute a research query with live UI."""
    import asyncio
    import uuid

    topic = args.topic
    run_id = args.run_id or str(uuid.uuid4())

    # Get stream manager
    stream_manager = get_stream_manager(run_id)

    # Create live display
    display = LiveResearchDisplay(console=console)

    async def run_with_display():
        """Run research and display concurrently."""
        # Start display task
        display_task = asyncio.create_task(display.run_async(stream_manager))

        # Start research task
        try:
            result = await run(topic, run_id=run_id, stream_manager=stream_manager)

            # Wait for display to finish
            await asyncio.sleep(0.5)  # Brief pause to show final state
            display_task.cancel()

            try:
                await display_task
            except asyncio.CancelledError:
                pass

            # Show results - prefer final report if available
            display_report = result.get("final_report") or result.get("report")

            if display_report:
                report_type = "Final Report" if result.get("final_report") else "Report"
                console.print(f"\n[bold]{report_type}:[/bold]\n")
                md = Markdown(display_report)
                console.print(md)

                # Save to file if requested
                if args.output:
                    output_path = Path(args.output)
                    output_path.write_text(display_report)
                    console.print(f"\n[green]Report saved to:[/green] {output_path}")

            # Show run data location
            run_dir = result.get("run_dir", "")
            timestamp = result.get("timestamp", "")

            console.print(f"\n[bold green]✅ Run completed at {timestamp}[/bold green]")
            console.print(f"[cyan]📁 Output folder:[/cyan] {run_dir}")
            console.print(f"[cyan]📄 Main report:[/cyan] final_report.md")

            return result

        except Exception as e:
            display_task.cancel()
            try:
                await display_task
            except asyncio.CancelledError:
                pass

            console.print(f"\n[bold red]Error:[/bold red] {e}")
            import traceback

            traceback.print_exc()
            sys.exit(1)

    # Run async function
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    loop.run_until_complete(run_with_display())


def cmd_resume(args):
    """Resume a previous research run."""
    run_id = args.run_id

    console.print(Panel(f"[bold cyan]Resuming Run:[/bold cyan] {run_id}"))

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Resuming research...", total=None)

        try:
            result = resume_sync(run_id)

            progress.update(task, completed=True)

            console.print("\n[bold green]Research Complete![/bold green]\n")
            console.print(f"[cyan]Run ID:[/cyan] {result['run_id']}")
            console.print(f"[cyan]Evidence Count:[/cyan] {result['evidence_count']}")

            if result.get("report"):
                console.print("\n[bold]Report:[/bold]\n")
                md = Markdown(result["report"])
                console.print(md)

        except Exception as e:
            progress.stop()
            console.print(f"[bold red]Error:[/bold red] {e}")
            sys.exit(1)


def cmd_cache(args):
    """Manage cache."""
    if args.action == "clear":
        clear_cache()
        console.print("[green]Cache cleared successfully[/green]")

    elif args.action == "stats":
        stats = get_cache_stats()
        console.print(Panel("[bold]Cache Statistics[/bold]"))
        console.print(f"[cyan]Size:[/cyan] {stats['size'] / 1024 / 1024:.2f} MB")
        console.print(f"[cyan]Items:[/cyan] {stats['count']}")
        console.print(f"[cyan]Limit:[/cyan] {stats['limit'] / 1024 / 1024:.2f} MB")


def main():
    """Main CLI entry point."""
    # Load environment variables
    from dotenv import load_dotenv

    load_dotenv()

    # Check for API key
    if not os.getenv("ANTHROPIC_API_KEY"):
        console.print(
            "[bold red]Error:[/bold red] ANTHROPIC_API_KEY not set in environment"
        )
        console.print("Please set it in .env file or export it:")
        console.print("  export ANTHROPIC_API_KEY='your-key-here'")
        sys.exit(1)

    parser = argparse.ArgumentParser(
        description="Deep Research Agent - AI-powered research automation"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Run command
    run_parser = subparsers.add_parser("run", help="Execute a research query")
    run_parser.add_argument("topic", help="Research topic or question")
    run_parser.add_argument("--run-id", help="Optional run ID")
    run_parser.add_argument("-o", "--output", help="Save report to file")
    run_parser.add_argument(
        "--live", action="store_true", help="Use live terminal UI with real-time updates"
    )
    run_parser.set_defaults(func=cmd_run)

    # Resume command
    resume_parser = subparsers.add_parser("resume", help="Resume a previous run")
    resume_parser.add_argument("run_id", help="Run ID to resume")
    resume_parser.set_defaults(func=cmd_resume)

    # Cache command
    cache_parser = subparsers.add_parser("cache", help="Manage cache")
    cache_parser.add_argument(
        "action", choices=["clear", "stats"], help="Cache action"
    )
    cache_parser.set_defaults(func=cmd_cache)

    # Parse and execute
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    args.func(args)


if __name__ == "__main__":
    main()
