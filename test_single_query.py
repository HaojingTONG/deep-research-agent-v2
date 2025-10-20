#!/usr/bin/env python3
"""Test a single simple query to diagnose the issue."""

import sys
import asyncio
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, str(Path(__file__).parent))

from src.core.tools import ddg_search


async def test_search():
    """Test if DuckDuckGo search is working."""
    print("Testing DuckDuckGo search...")
    print("-" * 60)

    query = "quantum computing"
    print(f"Query: {query}")
    print("Searching...")

    try:
        results = await ddg_search(query, max_results=3)

        print(f"\n✅ Found {len(results)} results")

        if results:
            print("\nFirst result:")
            print(f"  Title: {results[0].get('title', 'No title')[:60]}")
            print(f"  URL: {results[0].get('url', 'No URL')[:60]}")
            print(f"  Snippet: {results[0].get('snippet', 'No snippet')[:100]}")
        else:
            print("\n⚠️  No results returned (may be rate limited)")

        return True
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_simple_research():
    """Test a simple research flow."""
    print("\n" + "=" * 60)
    print("Testing Simple Research Flow")
    print("=" * 60)

    from src.agents import clarify_node, plan_node

    # Test clarify
    print("\n[1/2] Testing CLARIFY agent...")
    state = {"topic": "quantum computing basics"}

    clarify_result = await clarify_node(state)
    print(f"  Clarified: {clarify_result.get('clarified_topic', 'NONE')[:60]}")
    print(f"  Questions: {len(clarify_result.get('research_questions', []))}")

    if not clarify_result.get('research_questions'):
        print("  ❌ No questions generated!")
        return False

    # Test plan
    print("\n[2/2] Testing PLAN agent...")
    state.update(clarify_result)

    plan_result = await plan_node(state)
    print(f"  Queries: {len(plan_result.get('search_queries', []))}")

    if plan_result.get('search_queries'):
        for i, q in enumerate(plan_result['search_queries'][:3], 1):
            print(f"    {i}. {q[:60]}")
    else:
        print("  ❌ No queries generated!")
        return False

    print("\n✅ Agents are working!")
    return True


async def main():
    """Run tests."""
    # Test 1: Search
    search_ok = await test_search()

    if not search_ok:
        print("\n⚠️  Search is failing. This may cause the CLI to hang.")
        print("   Try again later or check your network connection.")
        return

    # Test 2: Simple flow
    await test_simple_research()


if __name__ == "__main__":
    print("🔍 Quick Diagnostic Test\n")
    asyncio.run(main())
