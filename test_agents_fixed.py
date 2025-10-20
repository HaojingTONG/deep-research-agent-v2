#!/usr/bin/env python3
"""Test the fixed agents to see if they now produce content."""

import sys
import asyncio
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

sys.path.insert(0, str(Path(__file__).parent))

from src.agents import clarify_node, plan_node, acquire_node


async def test_full_pipeline():
    """Test the full pipeline of clarify → plan → acquire."""
    print("=" * 80)
    print("TESTING FIXED AGENT PIPELINE")
    print("=" * 80)

    # Step 1: Clarify
    print("\n[1/3] CLARIFY AGENT")
    print("-" * 80)
    topic = "What are the recent breakthroughs in quantum computing?"

    state = {"topic": topic}
    print(f"Input: {topic}")

    clarify_result = await clarify_node(state)
    print(f"\nOutput:")
    print(f"  Clarified Topic: {clarify_result.get('clarified_topic')}")
    print(f"  Research Questions ({len(clarify_result.get('research_questions', []))}):")
    for i, q in enumerate(clarify_result.get('research_questions', []), 1):
        print(f"    {i}. {q}")

    if not clarify_result.get('research_questions'):
        print("\n❌ FAILED: No research questions generated")
        return False

    # Step 2: Plan
    print("\n[2/3] PLAN AGENT")
    print("-" * 80)
    state.update(clarify_result)

    plan_result = await plan_node(state)
    print(f"\nOutput:")
    print(f"  Search Queries ({len(plan_result.get('search_queries', []))}):")
    for i, q in enumerate(plan_result.get('search_queries', []), 1):
        print(f"    {i}. {q}")
    print(f"  Strategy: {plan_result.get('research_strategy', 'N/A')[:100]}...")

    if not plan_result.get('search_queries'):
        print("\n❌ FAILED: No search queries generated")
        return False

    # Step 3: Acquire (test with just 1 query)
    print("\n[3/3] ACQUIRE AGENT")
    print("-" * 80)
    state.update(plan_result)
    # Limit to 2 queries for testing
    state['search_queries'] = state['search_queries'][:2]

    print(f"Executing {len(state['search_queries'])} search queries...")
    acquire_result = await acquire_node(state)

    evidence = acquire_result.get('evidence', [])
    print(f"\nOutput:")
    print(f"  Evidence Items: {len(evidence)}")

    if evidence:
        print(f"\n  Sample Evidence:")
        for i, item in enumerate(evidence[:2], 1):
            print(f"    {i}. {item.get('title', 'No title')[:60]}")
            print(f"       URL: {item.get('url', 'No URL')[:60]}")
            print(f"       Content: {len(item.get('content', ''))} chars")
    else:
        print("\n⚠️  WARNING: No evidence acquired (may be network issue)")

    # Summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"✅ Clarified Topic: {bool(clarify_result.get('clarified_topic'))}")
    print(f"✅ Research Questions: {len(clarify_result.get('research_questions', []))}")
    print(f"✅ Search Queries: {len(plan_result.get('search_queries', []))}")
    print(f"✅ Evidence Items: {len(evidence)}")

    if clarify_result.get('research_questions') and plan_result.get('search_queries'):
        print("\n🎉 SUCCESS! Agents are now producing content.")
        return True
    else:
        print("\n❌ PARTIAL: Some agents still not working properly.")
        return False


async def main():
    """Run the test."""
    try:
        success = await test_full_pipeline()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
