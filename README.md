# Deep Research Agent v2

A production-grade multi-agent research system powered by LangGraph and Claude that autonomously conducts comprehensive research on any topic.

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

## Key Features

- **Multi-Agent Architecture**: Specialized agents for clarification, planning, acquisition, scoring, alignment, synthesis, evaluation, and report writing
- **Intelligent Search & Crawl**: Automated web search using DuckDuckGo and content extraction with Trafilatura
- **Evidence Scoring**: 0-5 scoring system for evaluating source quality and relevance
- **Academic Report Generation**: Automatically generates comprehensive final reports when quality threshold is met
- **Real-Time Observability**: Live terminal UI and SSE dashboard for monitoring research progress
- **Caching & Persistence**: DiskCache/SQLite for efficient data storage
- **Human-Readable Output**: Timestamp-based directory structure (YYYY-MM-DD_HH-MM-SS) for easy navigation
- **Resumable Runs**: Pause and resume research sessions

## Architecture

```
deep-research-agent-v2/
├─ src/
│  ├─ agents/          # Specialized research agents
│  ├─ core/            # Core utilities and services
│  ├─ pipelines/       # LangGraph orchestration
│  ├─ templates/       # Report templates
│  ├─ ui/              # Terminal UI components
│  ├─ dashboard/       # Web dashboard (FastAPI + SSE)
│  └─ data/            # Runtime data and cache
│     └─ runs/
│        └─ YYYY-MM-DD_HH-MM-SS/  # Timestamp-based run directories
│           ├─ evidence.jsonl      # Collected evidence with scores
│           ├─ report.md           # Intermediate synthesis report
│           ├─ final_report.md     # Final academic-style report
│           └─ stream.ndjson       # Real-time event stream log
```

## Installation

### Prerequisites

- Python 3.10+
- Anthropic API key

### Setup

1. Clone the repository:
```bash
git clone <repo-url>
cd deep-research-agent-v2
```

2. Run setup script:
```bash
./setup.sh
```

This will:
- Create a virtual environment
- Install all dependencies
- Copy `.env.example` to `.env`

3. Configure environment:
```bash
# Edit .env and add your API key
ANTHROPIC_API_KEY=your_key_here
```

4. Activate the virtual environment:
```bash
source venv/bin/activate
```

## Usage

### CLI Commands

**Run a research query:**
```bash
python src/cli.py run "What are the latest developments in quantum computing?"
```

**Run with live terminal UI:**
```bash
python src/cli.py run "quantum computing challenges" --live
```

**Specify output file:**
```bash
python src/cli.py run "AI in medicine" -o my_report.md
```

**Resume a previous run:**
```bash
python src/cli.py resume 2025-10-20_15-30-45
```

### Python API

```python
from src.pipelines.runner import run
import asyncio

result = await run(topic="Your research topic here")
print(result["final_report_markdown"])
```

## Agent Overview

- **Clarify**: Refines vague research questions into specific, answerable queries
- **Plan**: Generates research strategy and diverse search queries
- **Acquire**: Executes searches and crawls web content from multiple sources
- **Score**: Evaluates evidence quality using 0-5 scale based on relevance, credibility, and depth
- **Align**: Resolves conflicts and deduplicates information across sources
- **Synthesize**: Generates comprehensive intermediate reports using templates
- **Evaluate**: Assesses research completeness and quality; determines if more research is needed
- **Report Writer**: Generates academic-style final reports with structured sections when quality threshold is met
- **Recover**: Handles errors and retries failed operations
- **Observability**: Provides real-time structured logging and monitoring

## Report Writer Agent

The Report Writer Agent generates comprehensive, academic-style final reports when research quality meets the threshold.

### Trigger Conditions

The report writer is triggered when:
- Research is marked complete (`is_complete = True`)
- **Completeness score >= 3.0** (0-5 scale)
- At least 3 pieces of evidence collected

OR:
- Maximum iterations reached (3 iterations)
- Completeness score >= 2.5
- At least 3 pieces of evidence

OR:
- At least 5 pieces of evidence collected (generates report regardless of score)

### Completeness Score Calculation

The completeness score (0-5 scale) is calculated as:

```python
completeness_score = average_evidence_quality × count_factor

where count_factor:
- 1.0 if evidence_count >= 5
- 0.9 if evidence_count >= 3
- 0.7 if evidence_count < 3
```

Example:
- 5 evidence items with average score 4.0 → completeness_score = 4.0
- 3 evidence items with average score 3.5 → completeness_score = 3.15
- 10 evidence items with average score 5.0 → completeness_score = 5.0

### Report Structure

Generated reports include:
- **Abstract** (150-250 words): Executive summary of findings
- **Introduction**: Context and background
- **Technical Barriers**: Current challenges and limitations
- **Potential Breakthroughs**: Recent advances and innovations
- **Applications in Medicine**: Medical and healthcare applications
- **Applications in Finance**: Financial sector use cases
- **Future Outlook**: Trends, predictions, and timeline
- **References**: All sources with hyperlinks

### Features

- **Source Integration**: Optionally revisits source URLs to fetch full content for enhanced report quality
- **Citation Management**: Maintains proper citations and eliminates redundancy
- **Academic Tone**: Professional, coherent reports suitable for research purposes
- **Guaranteed Output**: `final_report.md` is always created; if generation fails, a placeholder explains why

## Output Structure

All research outputs are organized in timestamp-based directories:

```
src/data/runs/2025-10-20_17-20-51/
├── evidence.jsonl       # All collected evidence with scores
├── report.md            # Intermediate synthesis report
├── final_report.md      # Final academic-style report ⭐
└── stream.ndjson        # Real-time event stream log
```

**Key Features:**
- **Human-readable naming**: Directory names use timestamp format `YYYY-MM-DD_HH-MM-SS`
- **Guaranteed final report**: `final_report.md` always exists (with explanation if generation fails)
- **Self-contained**: Each run's outputs are isolated in its own directory
- **Easy navigation**: Quickly find reports by date/time

The CLI automatically displays:
```
✅ Run completed at 2025-10-20_17-20-51
📁 Output folder: src/data/runs/2025-10-20_17-20-51/
📄 Main report: final_report.md
```

## Observability & Monitoring

### Live Terminal UI

Run research with real-time terminal visualization:

```bash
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

Start the dashboard server:

```bash
uvicorn src.dashboard.app:app --reload
```

Then open http://localhost:8000 in your browser to monitor runs in real-time:
- 📡 Real-time event streaming via Server-Sent Events (SSE)
- 📈 Live metrics: tokens, costs, node progress
- 🎯 Node execution timeline with status updates
- 📜 Event log with searchable history

### Event Schema

All events follow a unified schema:

```json
{
  "ts": "2025-01-20T10:30:45.123Z",
  "run_id": "2025-10-20_17-20-51",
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

### Cost Tracking

LLM costs are automatically calculated based on model pricing:
- Claude Sonnet 4.5: $3/1M input tokens, $15/1M output tokens
- Claude 3.5 Sonnet: $3/1M input tokens, $15/1M output tokens
- Claude 3.5 Haiku: $0.8/1M input tokens, $4/1M output tokens

All costs are tracked per-node and accumulated in real-time metrics.

## Configuration

Create a `.env` file (copied from `.env.example`):

```bash
# Required
ANTHROPIC_API_KEY=your_key_here

# Optional
MODEL_NAME=claude-sonnet-4-20250514  # Default model
MAX_ITERATIONS=3                      # Max research iterations
CACHE_TTL_HOURS=24                   # Cache expiration time
```

## Development

### Install Development Dependencies

```bash
pip install -e ".[dev]"
```

### Run Tests

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_event_system.py

# Run with coverage
pytest --cov=src tests/
```

### Format Code

```bash
# Format with black
black src/

# Lint with ruff
ruff check src/

# Type check with mypy
mypy src/
```

## Project Workflow

1. **Clarify** → Refine research question
2. **Plan** → Generate search queries
3. **Acquire** → Execute searches and fetch content
4. **Score** → Evaluate evidence quality (0-5 scale)
5. **Align** → Resolve conflicts and deduplicate
6. **Synthesize** → Generate intermediate report
7. **Evaluate** → Assess completeness
8. **Decision Point**:
   - If complete & quality >= 3.0 → **Report Writer** → Generate final report
   - If incomplete & iterations < 3 → Loop back to **Plan** for more research
   - Otherwise → End with intermediate report

## Common Issues

### 1. No final_report.md generated

**Reason**: Quality score didn't meet threshold

**Solution**:
- Check completeness score in terminal output
- Ensure at least 3 pieces of evidence were collected
- Try a more specific research topic
- Lower the threshold by editing `src/pipelines/graph.py` (line 63)

### 2. Search returns no results

**Reason**: DuckDuckGo rate limiting or network issues

**Solution**:
- Wait a few seconds and retry
- Check your internet connection
- Try a different search query

### 3. Import errors

**Reason**: Dependencies not installed or wrong Python version

**Solution**:
```bash
# Ensure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -e .
```

## License

MIT

## Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes with tests
4. Submit a pull request

## Acknowledgments

- Built with [LangGraph](https://github.com/langchain-ai/langgraph) for workflow orchestration
- Powered by [Anthropic Claude](https://www.anthropic.com/) for intelligent research
- Web search via [DuckDuckGo](https://duckduckgo.com/)
- Content extraction with [Trafilatura](https://github.com/adbar/trafilatura)
