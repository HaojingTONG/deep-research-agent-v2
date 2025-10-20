"""Evaluate agent - assesses research completeness and quality."""

from typing import Any
from ..core.state import ResearchState
from ..core.llm import get_llm
from ..agents.observability import log_agent_event


async def evaluate_node(state: dict) -> dict[str, Any]:
    """
    Evaluate the completeness and quality of the research.

    Args:
        state: Current research state with report

    Returns:
        Updated state with evaluation results and completion status
    """
    research_questions = state.get("research_questions", [])
    evidence = state.get("evidence", [])
    report = state.get("report", "")
    iteration = state.get("iteration", 0)

    log_agent_event("evaluate", "start", {"questions_count": len(research_questions), "iteration": iteration})

    llm = get_llm()

    avg_score = sum(e.get("score", 0) for e in evidence) / len(evidence) if evidence else 0

    prompt = f"""You are a research quality evaluator. Assess whether the research is complete.

Original Questions:
{research_questions}

Evidence Count: {len(evidence)}
Average Evidence Score: {avg_score}

Report Preview:
{report[:1000] if report else "No report generated"}

Evaluate:
1. Are all research questions adequately answered? (yes/no for each)
2. Is the evidence quality sufficient? (score 1-5)
3. Are there critical gaps that need more research?
4. Overall completeness score (0-100%)

Provide structured assessment."""

    try:
        response = await llm.ainvoke(prompt)

        # Extract content
        content = response.content if hasattr(response, 'content') else str(response)

        # For now, use simple heuristics for evaluation

        # Force completion after 3 iterations to prevent infinite loops
        max_iterations = 3
        if iteration >= max_iterations:
            print(f"\n✓ Reached maximum iterations ({max_iterations}), finalizing report...")
            is_complete = True
        else:
            # Consider complete if we have:
            # - At least 3 pieces of evidence
            # - Average score >= 2.5 (lowered from 3.0)
            # - Report is generated (at least 200 chars)
            is_complete = (
                len(evidence) >= 3 and
                avg_score >= 2.5 and
                len(report) > 200
            )

        # Calculate completeness score (0-5 scale) based on evidence quantity and quality
        # Formula: Base score from average evidence quality, adjusted by evidence count
        if len(evidence) > 0:
            # Base score from evidence quality (0-5)
            quality_score = avg_score

            # Evidence count factor:
            # - 5+ evidence items: 1.0x multiplier
            # - 3-4 items: 0.9x multiplier
            # - 1-2 items: 0.7x multiplier
            if len(evidence) >= 5:
                count_factor = 1.0
            elif len(evidence) >= 3:
                count_factor = 0.9
            else:
                count_factor = 0.7

            completeness_score = min(5.0, quality_score * count_factor)
        else:
            completeness_score = 0.0

        # Identify gaps (simplified)
        gaps = []
        if len(evidence) < 5:
            gaps.append("Need more diverse sources")
        if avg_score < 3.5:
            gaps.append("Need higher quality sources")
        if not research_questions:
            gaps.append("Research questions not defined")

        log_agent_event(
            "evaluate",
            "complete",
            {
                "is_complete": is_complete,
                "completeness_score": completeness_score,
                "gaps_count": len(gaps)
            },
        )

        return {
            "is_complete": is_complete,
            "completeness_score": completeness_score,
            "research_gaps": gaps,
        }

    except Exception as e:
        log_agent_event("evaluate", "error", {"error": str(e)})
        raise
