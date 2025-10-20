"""Plan agent - generates research strategy and search queries."""

from typing import Any
from ..core.state import ResearchState
from ..core.llm import get_llm
from ..agents.observability import log_agent_event


async def plan_node(state: dict) -> dict[str, Any]:
    """
    Generate a research plan with search queries and strategy.

    Args:
        state: Current research state with clarified topic and questions

    Returns:
        Updated state with research plan and search queries
    """
    clarified_topic = state.get("clarified_topic", state.get("topic", ""))
    research_questions = state.get("research_questions", [])

    log_agent_event("plan", "start", {"topic": clarified_topic})

    print("\n📋 PLAN: Generating search queries...")
    llm = get_llm()

    prompt = f"""You are a research planning agent. Create SHORT, targeted search queries for web research.

Topic: {clarified_topic}
Questions to Answer: {research_questions}

IMPORTANT: Each query must be SHORT (3-6 words maximum). Use simple, common terms.

Provide your response in this EXACT format:

SEARCH QUERIES:
1. [Short 3-6 word query]
2. [Short 3-6 word query]
3. [Short 3-6 word query]
4. [Short 3-6 word query]
5. [Short 3-6 word query]

STRATEGY:
[Brief description of research approach]

Generate 5 SHORT, diverse search queries. Examples of GOOD queries:
- "quantum computing basics"
- "quantum computer applications"
- "quantum vs classical computing"

BAD queries (too long):
- "quantum mechanics principles qubits superposition entanglement coherence"
"""

    try:
        response = await llm.ainvoke(prompt)

        # Extract content
        content = response.content if hasattr(response, 'content') else str(response)

        # Parse search queries
        search_queries = []
        if "SEARCH QUERIES:" in content:
            lines = content.split('\n')
            in_queries = False
            for line in lines:
                if "SEARCH QUERIES:" in line:
                    in_queries = True
                    continue
                if "STRATEGY:" in line:
                    break
                if in_queries and line.strip():
                    clean_line = line.strip()
                    if clean_line and not clean_line.startswith('['):
                        # Remove leading numbers and dots
                        import re
                        query = re.sub(r'^\d+\.?\s*', '', clean_line)
                        if query and len(query) > 5:
                            search_queries.append(query)

        # Parse strategy
        strategy = ""
        if "STRATEGY:" in content:
            lines = content.split('\n')
            in_strategy = False
            strategy_lines = []
            for line in lines:
                if "STRATEGY:" in line:
                    in_strategy = True
                    continue
                if in_strategy and line.strip():
                    if not line.strip().startswith('['):
                        strategy_lines.append(line.strip())
            strategy = " ".join(strategy_lines)

        # If parsing failed, generate basic queries based on questions
        if not search_queries and research_questions:
            search_queries = [q[:100] for q in research_questions[:5]]
        elif not search_queries:
            search_queries = [f"{clarified_topic} overview", f"{clarified_topic} latest developments"]

        # IMPORTANT: Truncate long queries (DuckDuckGo doesn't like long queries)
        max_query_length = 60  # Maximum 60 characters
        truncated_queries = []
        for query in search_queries:
            if len(query) > max_query_length:
                # Truncate at word boundary
                truncated = query[:max_query_length].rsplit(' ', 1)[0]
                truncated_queries.append(truncated)
                print(f"  ⚠️  Truncated long query: {query[:40]}... → {truncated}")
            else:
                truncated_queries.append(query)

        search_queries = truncated_queries[:5]  # Limit to 5 queries

        log_agent_event("plan", "complete", {
            "queries_count": len(search_queries),
            "strategy_length": len(strategy)
        })

        print(f"  ✓ Generated {len(search_queries)} search queries")

        return {
            "search_queries": search_queries,
            "research_strategy": strategy or "Comprehensive web search across multiple sources",
        }
    except Exception as e:
        log_agent_event("plan", "error", {"error": str(e)})
        raise
