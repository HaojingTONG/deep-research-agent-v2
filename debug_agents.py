#!/usr/bin/env python3
"""Debug script to test individual agents and see their outputs."""

import sys
import asyncio
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

sys.path.insert(0, str(Path(__file__).parent))

from src.agents import clarify_node, plan_node
from src.core.llm import get_llm


async def test_clarify_agent():
    """Test the clarify agent."""
    print("=" * 80)
    print("TESTING CLARIFY AGENT")
    print("=" * 80)

    test_state = {
        "topic": "The Future of Quantum Computing: Explore the current limitations, potential breakthroughs, and the industries (like medicine or finance) that will be most revolutionized by it."
    }

    print(f"\nInput topic: {test_state['topic']}\n")

    try:
        result = await clarify_node(test_state)

        print("Output:")
        print(f"  clarified_topic: {result.get('clarified_topic')}")
        print(f"  research_questions: {result.get('research_questions')}")

        if not result.get('research_questions'):
            print("\n⚠️  WARNING: No research questions generated!")
            print("   The clarify agent needs to parse LLM responses properly.")

        return result
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return None


async def test_plan_agent():
    """Test the plan agent."""
    print("\n" + "=" * 80)
    print("TESTING PLAN AGENT")
    print("=" * 80)

    test_state = {
        "topic": "Quantum Computing",
        "clarified_topic": "Future of Quantum Computing: limitations, breakthroughs, and industry impact",
        "research_questions": [
            "What are the current technical limitations of quantum computers?",
            "What recent breakthroughs have been achieved in quantum computing?",
            "How will quantum computing revolutionize medicine?",
            "What is the potential impact on the finance industry?"
        ]
    }

    print(f"\nInput:")
    print(f"  clarified_topic: {test_state['clarified_topic']}")
    print(f"  research_questions: {test_state['research_questions']}\n")

    try:
        result = await plan_node(test_state)

        print("Output:")
        print(f"  search_queries: {result.get('search_queries')}")
        print(f"  research_strategy: {result.get('research_strategy')}")

        if not result.get('search_queries'):
            print("\n⚠️  WARNING: No search queries generated!")
            print("   The plan agent needs to parse LLM responses properly.")

        return result
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return None


async def test_llm_directly():
    """Test LLM directly to see what it returns."""
    print("\n" + "=" * 80)
    print("TESTING LLM DIRECTLY")
    print("=" * 80)

    llm = get_llm()

    prompt = """You are a research planning agent. Break down this topic into specific questions.

Topic: Quantum Computing Applications

Provide exactly 3 specific research questions. Format as a numbered list."""

    print(f"\nPrompt:\n{prompt}\n")

    try:
        response = await llm.ainvoke(prompt)

        print("Response:")
        print(f"  Type: {type(response)}")
        print(f"  Content: {response.content if hasattr(response, 'content') else response}")

        # Show how to access the content
        if hasattr(response, 'content'):
            print(f"\n✅ Access content with: response.content")
            print(f"   Content type: {type(response.content)}")

        return response
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return None


async def check_audit_logs():
    """Check the audit logs to see what happened."""
    print("\n" + "=" * 80)
    print("CHECKING AUDIT LOGS")
    print("=" * 80)

    audit_file = Path("src/data/runs/audit.ndjson")

    if not audit_file.exists():
        print("No audit log found yet.")
        return

    import json

    print("\nRecent events:")
    with open(audit_file) as f:
        lines = f.readlines()
        for line in lines[-10:]:  # Last 10 events
            event = json.loads(line)
            print(f"  [{event['event']}] {event['agent']}: {event.get('metadata', {})}")


async def main():
    """Run all tests."""
    print("🐛 Agent Debugger\n")

    # Test LLM directly first
    await test_llm_directly()

    # Test clarify agent
    await test_clarify_agent()

    # Test plan agent
    await test_plan_agent()

    # Check logs
    await check_audit_logs()

    print("\n" + "=" * 80)
    print("DIAGNOSIS")
    print("=" * 80)
    print("""
The issue is that agents have TODO comments for parsing LLM responses:
  - clarify_node: clarified_topic = state.topic  # TODO: Parse from response
  - plan_node: search_queries = []  # TODO: Parse from response

This means:
  1. The LLM is being called
  2. But the response is not being parsed
  3. So no questions, queries, or evidence are generated
  4. Result: empty report

SOLUTION: We need to implement proper response parsing in each agent.
See the file: fix_agents_parsing.py (will be created next)
    """)
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(main())
