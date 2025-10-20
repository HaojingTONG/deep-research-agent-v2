"""Clarify agent - refines vague research questions into specific queries."""

from typing import Any
from ..core.state import ResearchState
from ..core.llm import get_llm
from ..agents.observability import log_agent_event


async def clarify_node(state: dict) -> dict[str, Any]:
    """
    Clarify and refine the research topic into specific, actionable questions.

    Args:
        state: Current research state containing the original topic

    Returns:
        Updated state with clarified topic and refined questions
    """
    topic = state.get("topic", "")
    log_agent_event("clarify", "start", {"topic": topic})

    print("\n🔍 CLARIFY: Analyzing research topic...")
    llm = get_llm()

    prompt = f"""You are a research clarification agent. Analyze this research topic and break it down.

Research Topic: {topic}

Provide your response in this EXACT format:

CLARIFIED TOPIC:
[One clear, focused sentence describing the refined topic]

RESEARCH QUESTIONS:
1. [First specific question]
2. [Second specific question]
3. [Third specific question]
4. [Fourth specific question (optional)]
5. [Fifth specific question (optional)]

KEY ASPECTS:
- [Aspect 1]
- [Aspect 2]
- [Aspect 3]"""

    try:
        response = await llm.ainvoke(prompt)

        # Extract content
        content = response.content if hasattr(response, 'content') else str(response)

        # Parse clarified topic
        clarified_topic = topic  # Default fallback
        if "CLARIFIED TOPIC:" in content:
            lines = content.split('\n')
            for i, line in enumerate(lines):
                if "CLARIFIED TOPIC:" in line:
                    # Get next non-empty line
                    for j in range(i + 1, len(lines)):
                        if lines[j].strip() and not lines[j].strip().startswith('['):
                            clarified_topic = lines[j].strip()
                            break
                    break

        # Parse research questions
        questions = []
        if "RESEARCH QUESTIONS:" in content:
            lines = content.split('\n')
            in_questions = False
            for line in lines:
                if "RESEARCH QUESTIONS:" in line:
                    in_questions = True
                    continue
                if "KEY ASPECTS:" in line:
                    break
                if in_questions and line.strip():
                    # Extract question (remove numbering)
                    clean_line = line.strip()
                    if clean_line and not clean_line.startswith('['):
                        # Remove leading numbers and dots
                        import re
                        question = re.sub(r'^\d+\.?\s*', '', clean_line)
                        if question and len(question) > 10:
                            questions.append(question)

        # If parsing failed, generate basic questions
        if not questions:
            questions = [
                f"What are the key aspects of {clarified_topic}?",
                f"What are the current developments in {clarified_topic}?",
                f"What are the future implications of {clarified_topic}?"
            ]

        log_agent_event("clarify", "complete", {
            "questions_count": len(questions),
            "clarified_topic": clarified_topic
        })

        print(f"  ✓ Generated {len(questions)} research questions")

        return {
            "clarified_topic": clarified_topic,
            "research_questions": questions,
        }
    except Exception as e:
        log_agent_event("clarify", "error", {"error": str(e)})
        raise
