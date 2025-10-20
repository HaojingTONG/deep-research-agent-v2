"""LangGraph definition for the research pipeline."""

from typing import TypedDict, Annotated
from operator import add
from langgraph.graph import StateGraph, END
from ..agents import (
    clarify_node,
    plan_node,
    acquire_node,
    score_node,
    align_node,
    synthesize_node,
    evaluate_node,
    recover_node,
    route_node,
    report_writer_node,
)


class ResearchGraphState(TypedDict, total=False):
    """State schema for the research graph using TypedDict."""

    topic: str
    run_id: str  # UUID for internal tracking
    run_dir: str  # Timestamp-based directory path
    clarified_topic: str
    research_questions: list[str]
    search_queries: list[str]
    research_strategy: str
    evidence: list[dict]
    is_aligned: bool
    report: str
    is_complete: bool
    completeness_score: float
    research_gaps: list[str]
    iteration: int

    # Report Writer fields
    final_report_markdown: str
    report_writer_revisit_links: bool
    report_writer_elapsed_ms: float
    report_writer_tokens: dict


def should_continue(state: dict) -> str:
    """
    Determine if research should continue or end.

    Args:
        state: Current research state

    Returns:
        "continue", "write_report", or "end"
    """
    completeness_score = state.get("completeness_score", 0.0)
    iteration = state.get("iteration", 0)
    evidence_count = len(state.get("evidence", []))

    # If evaluation shows research is complete
    if state.get("is_complete", False):
        # Generate final report if we have enough evidence and decent quality
        # Lower threshold: >= 3.0 (was 4.0) to be more permissive
        if completeness_score >= 3.0 and evidence_count >= 3:
            return "write_report"
        elif evidence_count >= 5:  # If we have lots of evidence, generate report anyway
            return "write_report"
        else:
            return "end"

    # If we hit iteration limit
    if iteration >= 3:
        # Generate report if we have any reasonable evidence
        if completeness_score >= 2.5 and evidence_count >= 3:
            return "write_report"
        elif evidence_count >= 5:  # Lots of evidence = generate report
            return "write_report"
        else:
            return "end"

    # If we need more research
    if state.get("research_gaps"):
        return "continue"

    # Default: if we have some evidence, try to generate a report
    if evidence_count >= 3:
        return "write_report"

    return "end"


def create_research_graph():
    """
    Create the LangGraph for research workflow.

    The graph flow:
    1. Clarify → Refine the research question
    2. Plan → Generate search queries
    3. Acquire → Execute searches and fetch content
    4. Score → Evaluate evidence quality
    5. Align → Resolve conflicts and deduplicate
    6. Synthesize → Generate report
    7. Evaluate → Assess completeness
    8. (Conditional) → Either continue research, write final report, or end
    9. Report Writer → Generate academic-style final report (if quality is high enough)

    Returns:
        Compiled StateGraph
    """
    # Create graph
    workflow = StateGraph(ResearchGraphState)

    # Add nodes
    workflow.add_node("clarify", clarify_node)
    workflow.add_node("plan", plan_node)
    workflow.add_node("acquire", acquire_node)
    workflow.add_node("score", score_node)
    workflow.add_node("align", align_node)
    workflow.add_node("synthesize", synthesize_node)
    workflow.add_node("evaluate", evaluate_node)
    workflow.add_node("recover", recover_node)
    workflow.add_node("report_writer", report_writer_node)

    # Set entry point
    workflow.set_entry_point("clarify")

    # Add edges
    workflow.add_edge("clarify", "plan")
    workflow.add_edge("plan", "acquire")
    workflow.add_edge("acquire", "score")
    workflow.add_edge("score", "align")
    workflow.add_edge("align", "synthesize")
    workflow.add_edge("synthesize", "evaluate")

    # Report writer leads to end
    workflow.add_edge("report_writer", END)

    # Conditional edge: continue research, write report, or end
    workflow.add_conditional_edges(
        "evaluate",
        should_continue,
        {
            "continue": "plan",  # Loop back for more research
            "write_report": "report_writer",  # Generate final report
            "end": END,
        },
    )

    # Compile graph with increased recursion limit
    # Default is 25, but we need more for iterative research (3 iterations × ~8 nodes each)
    app = workflow.compile()

    return app


# For visualization (requires graphviz)
def visualize_graph():
    """Generate a visual representation of the graph."""
    graph = create_research_graph()
    try:
        return graph.get_graph().draw_mermaid()
    except Exception as e:
        print(f"Visualization error: {e}")
        return None
