"""Evidence quality scoring system (0-5 scale)."""

from typing import Any
from .llm import get_llm


async def score_evidence(content: str, topic: str, query: str) -> float:
    """
    Score a piece of evidence for quality and relevance.

    Scoring criteria:
    - 5: Highly relevant, authoritative source, recent, comprehensive
    - 4: Very relevant, credible source, good coverage
    - 3: Moderately relevant, acceptable source
    - 2: Somewhat relevant, questionable source or outdated
    - 1: Minimally relevant, poor quality
    - 0: Irrelevant or unreliable

    Args:
        content: Text content to score
        topic: Research topic
        query: Search query that found this content

    Returns:
        Score from 0.0 to 5.0
    """
    llm = get_llm(temperature=0.0)

    # Truncate content for scoring (first 2000 chars)
    content_preview = content[:2000] if len(content) > 2000 else content

    prompt = f"""Score this evidence for a research project on: {topic}

Search Query: {query}

Content Preview:
{content_preview}

Score the evidence on a scale of 0-5 based on:
1. Relevance to the topic (0-2 points)
2. Source credibility and authority (0-2 points)
3. Content quality and comprehensiveness (0-1 point)

Scoring guide:
- 5: Highly relevant, authoritative source, comprehensive
- 4: Very relevant, credible source, good coverage
- 3: Moderately relevant, acceptable source
- 2: Somewhat relevant, questionable source or outdated
- 1: Minimally relevant, poor quality
- 0: Irrelevant or unreliable

Respond with ONLY a single number (0, 1, 2, 3, 4, or 5)."""

    try:
        response = await llm.ainvoke(prompt)
        score_text = response.content.strip()

        # Extract number from response
        score = float(score_text)

        # Clamp to valid range
        score = max(0.0, min(5.0, score))

        return score

    except Exception as e:
        print(f"Scoring error: {e}")
        # Default to middle score on error
        return 2.5


def calculate_average_score(evidence_list: list[dict[str, Any]]) -> float:
    """
    Calculate average score across evidence items.

    Args:
        evidence_list: List of evidence items with 'score' field

    Returns:
        Average score
    """
    scores = [e.get("score", 0) for e in evidence_list if e.get("score") is not None]

    if not scores:
        return 0.0

    return sum(scores) / len(scores)


def filter_by_score(evidence_list: list[dict[str, Any]], min_score: float = 2.0) -> list[dict[str, Any]]:
    """
    Filter evidence by minimum score threshold.

    Args:
        evidence_list: List of evidence items
        min_score: Minimum score threshold

    Returns:
        Filtered list
    """
    return [e for e in evidence_list if e.get("score", 0) >= min_score]
