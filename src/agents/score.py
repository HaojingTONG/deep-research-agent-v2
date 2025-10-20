"""Score agent - evaluates evidence quality on a 0-5 scale."""

from typing import Any
from ..core.state import ResearchState
from ..core.scoring import score_evidence
from ..agents.observability import log_agent_event


async def score_node(state: dict) -> dict[str, Any]:
    """
    Score each piece of evidence for relevance and quality (0-5 scale).

    Scoring criteria:
    - 5: Highly relevant, authoritative source, recent, comprehensive
    - 4: Very relevant, credible source, good coverage
    - 3: Moderately relevant, acceptable source
    - 2: Somewhat relevant, questionable source or outdated
    - 1: Minimally relevant, poor quality
    - 0: Irrelevant or unreliable

    Args:
        state: Current research state with unscored evidence

    Returns:
        Updated state with scored evidence
    """
    evidence = state.get("evidence", [])
    clarified_topic = state.get("clarified_topic", state.get("topic", ""))

    log_agent_event("score", "start", {"evidence_count": len(evidence)})

    print(f"\n⭐ SCORE: Evaluating {len(evidence)} pieces of evidence...")

    scored_evidence = []

    try:
        for item in evidence:
            score = await score_evidence(
                content=item.get("content", ""),
                topic=clarified_topic,
                query=item.get("query", ""),
            )

            scored_item = {**item, "score": score}
            scored_evidence.append(scored_item)

        # Filter out low-quality evidence (score < 2)
        filtered_evidence = [e for e in scored_evidence if e.get("score", 0) >= 2]

        log_agent_event(
            "score",
            "complete",
            {
                "total": len(scored_evidence),
                "filtered": len(filtered_evidence),
                "avg_score": sum(e["score"] for e in scored_evidence) / len(scored_evidence)
                if scored_evidence
                else 0,
            },
        )

        return {"evidence": filtered_evidence}

    except Exception as e:
        log_agent_event("score", "error", {"error": str(e)})
        raise
