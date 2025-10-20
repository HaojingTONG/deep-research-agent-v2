#!/usr/bin/env python3
"""Quick test to verify basic functionality without calling APIs."""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

def test_imports():
    """Test that all modules can be imported."""
    print("Testing imports...")

    try:
        from src.core.state import ResearchState, Evidence
        print("  ✅ state module")

        from src.core.tools import ddg_search, fetch_url, url_normalize
        print("  ✅ tools module")

        from src.core.cache import get_cache, clear_cache
        print("  ✅ cache module")

        from src.core.llm import get_llm, get_model_for_tier
        print("  ✅ llm module")

        from src.core.scoring import calculate_average_score
        print("  ✅ scoring module")

        from src.core.jinja_env import get_template
        print("  ✅ jinja_env module")

        from src.agents.route import route_node
        print("  ✅ agents module")

        from src.pipelines.graph import create_research_graph
        print("  ✅ pipelines module")

        return True
    except Exception as e:
        print(f"  ❌ Import failed: {e}")
        return False


def test_state_creation():
    """Test state model creation."""
    print("\nTesting state creation...")

    try:
        from src.core.state import ResearchState, Evidence

        # Create a basic state
        state = ResearchState(
            topic="Test quantum computing",
            clarified_topic="Quantum computing fundamentals",
            research_questions=["What is quantum computing?"],
        )

        assert state.topic == "Test quantum computing"
        assert state.iteration == 0
        print("  ✅ State creation works")

        # Create evidence
        evidence = Evidence(
            query="test query",
            url="https://example.com",
            title="Test",
            content="Test content",
            score=4.5,
        )

        assert evidence.score == 4.5
        print("  ✅ Evidence model works")

        return True
    except Exception as e:
        print(f"  ❌ State creation failed: {e}")
        return False


def test_url_normalize():
    """Test URL normalization."""
    print("\nTesting URL normalization...")

    try:
        from src.core.tools import url_normalize

        url1 = url_normalize("https://www.example.com/path/")
        assert url1 == "https://example.com/path", f"Got: {url1}"

        url2 = url_normalize("HTTP://Example.COM/PAGE?query=1#section")
        assert url2 == "http://example.com/PAGE", f"Got: {url2}"

        print("  ✅ URL normalization works")
        return True
    except Exception as e:
        print(f"  ❌ URL normalization failed: {e}")
        return False


def test_graph_creation():
    """Test graph creation (without execution)."""
    print("\nTesting graph creation...")

    try:
        from src.pipelines.graph import create_research_graph

        graph = create_research_graph()
        assert graph is not None
        print("  ✅ Graph creation works")

        return True
    except Exception as e:
        print(f"  ❌ Graph creation failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_cache():
    """Test cache functionality."""
    print("\nTesting cache...")

    try:
        from src.core.cache import get_cache, clear_cache, get_cache_stats

        cache = get_cache()

        # Test set/get
        cache.set("test_key", "test_value")
        value = cache.get("test_key")
        assert value == "test_value"

        # Test stats
        stats = get_cache_stats()
        assert "size" in stats
        assert "count" in stats

        # Clean up
        cache.delete("test_key")

        print("  ✅ Cache works")
        return True
    except Exception as e:
        print(f"  ❌ Cache failed: {e}")
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("Quick Functionality Test")
    print("=" * 60)

    tests = [
        test_imports,
        test_state_creation,
        test_url_normalize,
        test_cache,
        test_graph_creation,
    ]

    results = []
    for test in tests:
        results.append(test())

    print("\n" + "=" * 60)
    passed = sum(results)
    total = len(results)

    if all(results):
        print(f"✅ All {total} tests passed!")
        print("\n🎉 Project is working correctly!")
        print("\nTo run a research query:")
        print("  python src/cli.py run \"Your question here\"")
        return 0
    else:
        print(f"❌ {total - passed}/{total} tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
