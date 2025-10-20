#!/usr/bin/env python3
"""Visualize the research workflow graph."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.pipelines.graph import create_research_graph

def visualize_with_mermaid():
    """Generate Mermaid diagram (text-based)."""
    graph = create_research_graph()

    try:
        mermaid = graph.get_graph().draw_mermaid()
        print("Mermaid Diagram:")
        print("=" * 80)
        print(mermaid)
        print("=" * 80)
        print("\nYou can visualize this at: https://mermaid.live/")
        return mermaid
    except Exception as e:
        print(f"Error generating Mermaid: {e}")
        return None


def visualize_with_png():
    """Generate PNG image (requires pygraphviz)."""
    graph = create_research_graph()

    try:
        from IPython.display import Image, display

        # Generate PNG
        png_data = graph.get_graph().draw_png()

        # Try to display if in Jupyter
        try:
            display(Image(png_data))
            print("✅ Graph displayed above!")
        except:
            # Save to file instead
            output_file = "workflow.png"
            with open(output_file, "wb") as f:
                f.write(png_data)
            print(f"✅ Graph saved to: {output_file}")

        return png_data
    except ImportError:
        print("❌ pygraphviz not installed. Install with: pip install pygraphviz")
        print("   Or use Mermaid visualization instead.")
        return None
    except Exception as e:
        print(f"❌ Error generating PNG: {e}")
        return None


def print_workflow_text():
    """Print a text-based workflow description."""
    print("\n" + "=" * 80)
    print("RESEARCH WORKFLOW")
    print("=" * 80)
    print("""
    ┌─────────────┐
    │   START     │
    └──────┬──────┘
           │
           ▼
    ┌─────────────┐
    │  CLARIFY    │  → Refine research question into specific queries
    └──────┬──────┘
           │
           ▼
    ┌─────────────┐
    │    PLAN     │  → Generate search queries and strategy
    └──────┬──────┘
           │
           ▼
    ┌─────────────┐
    │  ACQUIRE    │  → Execute searches, fetch web content
    └──────┬──────┘
           │
           ▼
    ┌─────────────┐
    │   SCORE     │  → Rate evidence quality (0-5 scale)
    └──────┬──────┘
           │
           ▼
    ┌─────────────┐
    │   ALIGN     │  → Resolve conflicts, deduplicate
    └──────┬──────┘
           │
           ▼
    ┌─────────────┐
    │ SYNTHESIZE  │  → Generate comprehensive report
    └──────┬──────┘
           │
           ▼
    ┌─────────────┐
    │  EVALUATE   │  → Assess completeness
    └──────┬──────┘
           │
           ▼
    ┌─────────────┐
    │  Complete?  │
    └──────┬──────┘
           │
    ┌──────┴──────┐
    │             │
    NO           YES
    │             │
    │             ▼
    │      ┌─────────────┐
    │      │     END     │
    │      └─────────────┘
    │
    └─► (Loop back to PLAN for more research, max 3 iterations)
    """)
    print("=" * 80)


def show_agent_details():
    """Show details about each agent."""
    print("\n" + "=" * 80)
    print("AGENT DETAILS")
    print("=" * 80)

    agents = [
        {
            "name": "CLARIFY",
            "input": "topic (string)",
            "output": "clarified_topic, research_questions[]",
            "purpose": "Refines vague topics into specific, answerable questions",
            "example": "Input: 'AI' → Output: 'AI in healthcare 2024', ['What are recent breakthroughs?', ...]"
        },
        {
            "name": "PLAN",
            "input": "clarified_topic, research_questions[]",
            "output": "search_queries[], research_strategy",
            "purpose": "Generates targeted search queries and research strategy",
            "example": "Output: ['AI healthcare breakthrough 2024', 'medical AI applications', ...]"
        },
        {
            "name": "ACQUIRE",
            "input": "search_queries[]",
            "output": "evidence[] (url, title, content)",
            "purpose": "Executes DuckDuckGo searches and fetches web content",
            "example": "Searches 5 queries × 5 results = up to 25 sources"
        },
        {
            "name": "SCORE",
            "input": "evidence[] (unscored)",
            "output": "evidence[] (with scores 0-5)",
            "purpose": "Evaluates each source for relevance and quality",
            "example": "Filters out low-quality sources (score < 2)"
        },
        {
            "name": "ALIGN",
            "input": "evidence[] (scored)",
            "output": "evidence[] (deduplicated, conflicts resolved)",
            "purpose": "Merges similar information, resolves contradictions",
            "example": "Groups similar sources and creates unified summaries"
        },
        {
            "name": "SYNTHESIZE",
            "input": "evidence[] (aligned)",
            "output": "report (markdown)",
            "purpose": "Generates comprehensive report using Jinja2 template",
            "example": "Creates formatted report with all findings"
        },
        {
            "name": "EVALUATE",
            "input": "report, evidence[]",
            "output": "is_complete (bool), completeness_score, research_gaps[]",
            "purpose": "Assesses if research answered all questions",
            "example": "Decides if more research is needed (max 3 iterations)"
        }
    ]

    for agent in agents:
        print(f"\n📦 {agent['name']}")
        print(f"   Purpose: {agent['purpose']}")
        print(f"   Input:   {agent['input']}")
        print(f"   Output:  {agent['output']}")
        print(f"   Example: {agent['example']}")

    print("\n" + "=" * 80)


def main():
    """Main function."""
    print("🔍 Research Workflow Visualizer\n")

    # Show text-based workflow
    print_workflow_text()

    # Show agent details
    show_agent_details()

    # Try Mermaid visualization
    print("\n" + "=" * 80)
    print("MERMAID DIAGRAM")
    print("=" * 80)
    visualize_with_mermaid()

    # Try PNG visualization
    print("\n" + "=" * 80)
    print("PNG VISUALIZATION")
    print("=" * 80)
    visualize_with_png()


if __name__ == "__main__":
    main()
