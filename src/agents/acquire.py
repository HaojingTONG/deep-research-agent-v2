"""Acquire agent - executes searches and crawls web content."""

from typing import Any
import asyncio
from ..core.state import ResearchState
from ..core.tools import ddg_search, fetch_url
from ..agents.observability import log_agent_event


async def acquire_node(state: dict) -> dict[str, Any]:
    """
    Execute search queries and fetch content from discovered URLs.

    Args:
        state: Current research state with search queries

    Returns:
        Updated state with acquired evidence from web sources
    """
    search_queries = state.get("search_queries", [])
    log_agent_event("acquire", "start", {"queries_count": len(search_queries)})

    evidence = []

    # Limit queries to avoid hanging
    max_queries = 5
    queries_to_execute = search_queries[:max_queries]

    print(f"\n🌐 ACQUIRE: Executing {len(queries_to_execute)} search queries...")

    try:
        # Execute all search queries with timeout
        for i, query in enumerate(queries_to_execute, 1):
            print(f"  [{i}/{len(queries_to_execute)}] Searching: {query[:50]}...")
            log_agent_event("acquire", "search", {"query": query, "index": i})

            try:
                # Add timeout for search
                search_results = await asyncio.wait_for(
                    ddg_search(query, max_results=5),
                    timeout=30.0  # 30 second timeout per query
                )
            except asyncio.TimeoutError:
                print(f"      ⚠️  Search timeout, skipping...")
                continue
            except Exception as e:
                print(f"      ⚠️  Search error: {str(e)[:50]}, skipping...")
                continue

            if not search_results:
                print(f"      ⚠️  No results found")
                continue

            print(f"      ✓ Found {len(search_results)} results")

            # Fetch content from each URL (limit to 5)
            fetch_tasks = [
                fetch_url(result["url"]) for result in search_results[:5] if result.get("url")
            ]

            if not fetch_tasks:
                continue

            try:
                # Add timeout for fetching
                contents = await asyncio.wait_for(
                    asyncio.gather(*fetch_tasks, return_exceptions=True),
                    timeout=60.0  # 60 second timeout for all fetches
                )
            except asyncio.TimeoutError:
                print(f"      ⚠️  Fetch timeout, skipping...")
                continue

            # Collect evidence
            successful = 0
            for result, content in zip(search_results[:5], contents):
                if isinstance(content, Exception):
                    continue

                if content and len(content) > 100:  # Minimum content length
                    evidence.append(
                        {
                            "query": query,
                            "url": result["url"],
                            "title": result.get("title", ""),
                            "content": content,
                            "score": None,  # Will be scored in next step
                        }
                    )
                    successful += 1

            print(f"      ✓ Fetched {successful} pages successfully")

        log_agent_event("acquire", "complete", {"evidence_count": len(evidence)})

        if not evidence:
            print("\n  ⚠️  WARNING: No evidence acquired. This may be due to:")
            print("     - Network issues")
            print("     - Rate limiting from search provider")
            print("     - Parsing failures")
            print("     Continuing with empty evidence...")

        return {"evidence": evidence}

    except Exception as e:
        log_agent_event("acquire", "error", {"error": str(e)})
        print(f"\n  ❌ ERROR in acquire: {e}")
        # Return empty evidence instead of raising
        return {"evidence": []}
