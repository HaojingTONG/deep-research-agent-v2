"""Align agent - resolves conflicts and deduplicates information."""

from typing import Any
from ..core.state import ResearchState
from ..core.llm import get_llm
from ..agents.observability import log_agent_event


async def align_node(state: dict) -> dict[str, Any]:
    """
    Identify and resolve conflicting information, deduplicate similar evidence.

    Args:
        state: Current research state with scored evidence

    Returns:
        Updated state with aligned, deduplicated evidence
    """
    evidence = state.get("evidence", [])
    clarified_topic = state.get("clarified_topic", state.get("topic", ""))

    log_agent_event("align", "start", {"evidence_count": len(evidence)})

    llm = get_llm()

    # For now, simply pass through evidence without clustering
    # TODO: Implement advanced clustering/grouping logic
    # For MVP, we just ensure all evidence is in the right format
    try:
        aligned_evidence = []

        # Simple pass-through with basic deduplication by URL
        seen_urls = set()
        for item in evidence:
            url = item.get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                aligned_evidence.append(item)

        # If we want to do grouping in the future:
        evidence_groups = [[item] for item in aligned_evidence[:10]]  # Group each item individually for now

        for group in evidence_groups[:0]:  # Skip grouping for now
            if len(group) == 1:
                aligned_evidence.append(group[0])
                continue

            # Use LLM to resolve conflicts and merge information
            prompt = f"""You are resolving conflicting information from multiple sources.

Topic: {clarified_topic}

Sources:
{[{"title": e.get("title", ""), "content": e.get("content", "")[:500]} for e in group]}

Identify:
1. Common facts across sources
2. Conflicting claims
3. Most reliable information based on source quality

Provide a unified, accurate summary."""

            response = await llm.ainvoke(prompt)

            # Create aligned evidence entry
            aligned_evidence.append(
                {
                    "content": response.content,  # Unified summary
                    "sources": [e.get("url", "") for e in group],
                    "score": max(e.get("score", 0) for e in group),
                }
            )

        log_agent_event(
            "align",
            "complete",
            {"original_count": len(evidence), "aligned_count": len(aligned_evidence)},
        )

        return {"evidence": aligned_evidence, "is_aligned": True}

    except Exception as e:
        log_agent_event("align", "error", {"error": str(e)})
        raise
