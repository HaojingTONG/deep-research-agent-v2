# Deep Research Agent

A multi-agent research system powered by LangGraph and Claude that autonomously conducts comprehensive research on any topic.

## Quick Start

```bash
# 1. Setup (creates venv, installs dependencies)
./setup.sh

# 2. Configure your API key
# Edit .env and add: ANTHROPIC_API_KEY=your_key_here

# 3. Activate venv
source venv/bin/activate

# 4. Run a research query
python src/cli.py run "What is quantum computing?"

# Output will be saved to: src/data/runs/YYYY-MM-DD_HH-MM-SS/
```

For detailed setup instructions, see [QUICKSTART.md](QUICKSTART.md)
For project status, see [STATUS.md](STATUS.md)

## Features

- **Multi-Agent Architecture**: Specialized agents for clarification, planning, acquisition, scoring, alignment, synthesis, evaluation, and recovery
- **Intelligent Search & Crawl**: Automated web search using DuckDuckGo and content extraction with Trafilatura
- **Evidence Scoring**: 0-5 scoring system for evaluating source quality and relevance
- **Conflict Resolution**: Automatic deduplication and alignment of conflicting information
- **Report Generation**: Jinja2-templated markdown reports with optional HTML export
- **Caching & Persistence**: DiskCache/SQLite for efficient data storage
- **Audit Logging**: NDJSON structured logs for full research traceability
- **Resumable Runs**: Pause and resume research sessions

## Architecture

```
deep-research-agent/
├─ src/
│  ├─ agents/          # Specialized research agents
│  ├─ core/            # Core utilities and services
│  ├─ pipelines/       # LangGraph orchestration
│  ├─ templates/       # Report templates
│  ├─ ui/              # Terminal UI components
│  ├─ dashboard/       # Web dashboard
│  └─ data/            # Runtime data and cache
│     └─ runs/
│        └─ YYYY-MM-DD_HH-MM-SS/  # Timestamp-based run directories
│           ├─ evidence.jsonl      # Collected evidence
│           ├─ report.md           # Intermediate report
│           ├─ final_report.md     # Final academic report
│           └─ stream.ndjson       # Event stream log
```

## Installation

1. Clone the repository:
```bash
git clone <repo-url>
cd deep-research-agent-v2
```

2. Install dependencies:
```bash
pip install -e .
```

3. Configure environment:
```bash
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

## Usage

### CLI

Run a research query:
```bash
research run "What are the latest developments in quantum computing?"
```

Resume a previous run:
```bash
research resume <run_id>
```

### Python API

```python
from src.pipelines.runner import run

result = run(topic="Your research topic here")
print(result["report"])
```

## Agent Overview

- **Clarify**: Refines vague research questions into specific queries
- **Plan**: Generates research strategy and search queries
- **Acquire**: Executes searches and crawls web content
- **Score**: Evaluates evidence quality (0-5 scale)
- **Align**: Resolves conflicts and deduplicates information
- **Synthesize**: Generates comprehensive reports using templates
- **Evaluate**: Assesses research completeness and quality
- **Report Writer**: Generates academic-style final reports with structured sections (Abstract, Introduction, Technical Barriers, Applications, Future Outlook, References)
- **Recover**: Handles errors and retries failed operations
- **Route**: Dynamically selects appropriate models for tasks
- **Observability**: Provides structured logging and monitoring

## Report Writer Agent

The Report Writer Agent generates comprehensive, academic-style final reports when research quality is high enough (completeness score ≥ 4.0).

### Features

- **Structured Output**: Generates reports with standardized sections:
  - Abstract (150-250 words)
  - Introduction
  - Technical Barriers
  - Potential Breakthroughs
  - Applications in Medicine
  - Applications in Finance
  - Future Outlook
  - References (with hyperlinks)

- **Source Integration**: Optionally revisits and fetches full content from source URLs to enhance report quality
- **Quality-based Triggering**: Automatically activates when research completeness score is ≥ 4.0
- **Citation Management**: Maintains proper citations and eliminates redundancy
- **Academic Tone**: Produces professional, coherent reports suitable for research purposes

### Output Locations

All research outputs are organized in timestamp-based directories for easy identification:

```
src/data/runs/2025-10-20_17-20-51/
├── evidence.jsonl       # All collected evidence with scores
├── report.md            # Intermediate synthesis report
├── final_report.md      # Final academic-style report
└── stream.ndjson        # Real-time event stream log
```

**Key Features:**
- **Human-readable naming**: Directory names use timestamp format `YYYY-MM-DD_HH-MM-SS`
- **Guaranteed final report**: `final_report.md` always exists (with placeholder if generation fails)
- **Self-contained**: Each run's outputs are isolated in its own directory
- **Easy navigation**: Quickly find reports by date/time

The CLI automatically displays:
```
✅ Run completed at 2025-10-20_17-20-51
📁 Output folder: src/data/runs/2025-10-20_17-20-51/
📄 Main report: final_report.md
```

### Configuration

You can control report writer behavior through state parameters:

```python
from src.pipelines.runner import run

result = await run(
    topic="Your research topic",
    # Optional: control whether to revisit links for full content
    # This is set in the initial state
)
```

By default, `report_writer_revisit_links` is `True`, meaning the agent will fetch full content from source URLs to enhance the report.

## Configuration

See `.env.example` for available configuration options.

## Observability & Visualization

Deep Research Agent v2 includes comprehensive real-time observability features to monitor research progress, track token usage, and visualize the execution pipeline.

### Live Terminal UI

Run research with real-time terminal visualization:

```bash
# Use --live flag for interactive terminal UI
python src/cli.py run "quantum computing challenges" --live
```

The live UI displays:
- ▶️ Current running node/agent with status indicators
- ⏱️ Elapsed time per node and overall execution
- 🔢 Real-time token usage (input/output) and cost estimates
- 📊 Node completion progress and error tracking
- 📝 LLM output token streaming

All events are automatically saved to `src/data/runs/{run_id}/stream.ndjson` for later analysis.

### Web Dashboard (SSE)

For web-based monitoring, start the dashboard server:

```bash
# Start the dashboard on http://localhost:8000
uvicorn src.dashboard.app:app --reload
```

Then open http://localhost:8000 in your browser and enter a run ID to monitor:
- 📡 Real-time event streaming via Server-Sent Events (SSE)
- 📈 Live metrics: tokens, costs, node progress
- 🎯 Node execution timeline with status updates
- 📜 Event log with searchable history

The dashboard provides:
- `GET /runs/{run_id}/events` - SSE stream endpoint
- `GET /runs/{run_id}/metrics` - Current metrics snapshot
- `GET /runs/{run_id}/history` - Historical event data

### Event Schema

All events follow a unified schema:

```json
{
  "ts": "2025-01-20T10:30:45.123Z",
  "run_id": "abc123...",
  "event": "node_started",
  "node": "clarify",
  "state_digest": "a1b2c3...",
  "elapsed_ms": 1234.5,
  "meta": {}
}
```

Event types:
- `run_started`, `run_finished`, `run_error`, `run_resumed`
- `node_started`, `node_finished`, `node_error`
- `edge_progress`
- `llm_started`, `llm_token`, `llm_completed`
- `metrics_update`

### Resume Support

When resuming a run, the event stream continues from where it left off:

```bash
# Resume a previous run
python src/cli.py resume <run_id>
```

The event stream will emit a `run_resumed` event and continue appending to the existing `stream.ndjson` file.

### Cost Tracking

LLM costs are automatically calculated based on model pricing:
- Claude Sonnet 4.5: $3/1M input tokens, $15/1M output tokens
- Claude 3.5 Sonnet: $3/1M input tokens, $15/1M output tokens
- Claude 3.5 Haiku: $0.8/1M input tokens, $4/1M output tokens

All costs are tracked per-node and accumulated in the metrics.

## Development

Install development dependencies:
```bash
pip install -e ".[dev]"
```

Run tests:
```bash
pytest
```

Format code:
```bash
black src/
ruff check src/
```

## License

MIT
