# Changelog

All notable changes to the Deep Research Agent project will be documented in this file.

## [0.1.0] - 2025-10-20

### Added
- Initial project skeleton with complete multi-agent architecture
- 9 specialized agents: clarify, plan, acquire, score, align, synthesize, evaluate, recover, route
- Core utilities: LLM client, caching, tools, scoring, logging
- LangGraph pipeline orchestration
- Jinja2 report templates
- Rich CLI interface
- Comprehensive test suite
- Documentation (README, QUICKSTART, STATUS)
- Setup automation (setup.sh, Makefile, check_setup.py)

### Fixed
- **DuckDuckGo Search API compatibility** (2025-10-20)
  - Updated `src/core/tools.py` to use `DDGS` instead of deprecated `AsyncDDGS`
  - Implemented async wrapper using `asyncio.to_thread` for compatibility
  - Fixed import error: `ImportError: cannot import name 'AsyncDDGS'`
  - Compatible with duckduckgo-search v8.1.1+

- **LangGraph state management** (2025-10-20)
  - Fixed `AttributeError: 'dict' object has no attribute 'evidence'`
  - Converted all agent nodes to use dictionary state access instead of object attributes
  - Updated `ResearchGraphState` to use TypedDict for proper LangGraph compatibility
  - Modified `runner.py` to create initial state as dictionary
  - All agents now use `state.get()` for safe dictionary access

- **Agent response parsing** (2025-10-20)
  - Fixed empty report issue: "Sources Analyzed: 0"
  - Implemented LLM response parsing in clarify_node (src/agents/clarify.py:24-101)
  - Implemented LLM response parsing in plan_node (src/agents/plan.py:26-102)
  - Fixed empty evidence_groups in align_node (src/agents/align.py:26-43)
  - Implemented heuristic evaluation in evaluate_node (src/agents/evaluate.py:54-93)
  - Added structured prompts with clear format expectations
  - Added fallback logic for parsing failures
  - Reports now generate with actual research content

### Added
- **Visualization and debugging tools** (2025-10-20)
  - `visualize_workflow.py` - ASCII and Mermaid workflow visualization
  - `debug_agents.py` - Individual agent testing and debugging
  - `test_agents_fixed.py` - Integration test for fixed agents
  - `AGENT_WORKFLOW_GUIDE.md` - Complete agent workflow documentation
  - `UNDERSTANDING_AGENTS.md` - Detailed explanation of agent operations
  - Workflow ASCII art showing complete research pipeline

### Technical Details
- Python 3.10+ required
- Uses LangGraph for workflow orchestration
- Claude (Anthropic) for LLM capabilities
- DuckDuckGo for web search
- Trafilatura for content extraction
- DiskCache for persistent caching
- Pydantic for data validation

### Known Issues
- None at this time

### Next Steps
- Enhance agent response parsing with structured outputs
- Implement evidence clustering algorithm in align agent
- Improve state restoration in resume functionality
- Add more comprehensive integration tests
