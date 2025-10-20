"""Research tools: search, fetch, and URL utilities."""

import asyncio
from typing import Any
from urllib.parse import urlparse, urlunparse
import httpx
import trafilatura
from ddgs import DDGS
from .cache import get_cache


def _ddg_search_sync(query: str, max_results: int = 10) -> list[dict[str, Any]]:
    """
    Synchronous DuckDuckGo search helper.

    Args:
        query: Search query
        max_results: Maximum number of results to return

    Returns:
        List of search results with title, url, snippet
    """
    import time

    try:
        # Add small delay to avoid rate limiting
        time.sleep(0.5)

        with DDGS() as ddgs:
            results = []
            # Use region='wt-wt' for worldwide results
            for result in ddgs.text(query, max_results=max_results, region='wt-wt'):
                results.append(
                    {
                        "title": result.get("title", ""),
                        "url": result.get("href", ""),
                        "snippet": result.get("body", ""),
                    }
                )
            return results
    except Exception as e:
        # Don't print full error, just note it happened
        return []


async def ddg_search(query: str, max_results: int = 10) -> list[dict[str, Any]]:
    """
    Search using DuckDuckGo (async wrapper).

    Args:
        query: Search query
        max_results: Maximum number of results to return

    Returns:
        List of search results with title, url, snippet
    """
    cache = get_cache()
    cache_key = f"search:{query}:{max_results}"

    # Check cache
    cached = cache.get(cache_key)
    if cached:
        return cached

    # Run sync search in thread pool
    results = await asyncio.to_thread(_ddg_search_sync, query, max_results)

    # Cache results
    if results:
        cache.set(cache_key, results)

    return results


async def fetch_url(url: str, timeout: int = 30) -> str:
    """
    Fetch and extract main content from a URL using trafilatura.

    Args:
        url: URL to fetch
        timeout: Request timeout in seconds

    Returns:
        Extracted text content
    """
    cache = get_cache()
    cache_key = f"url:{url}"

    # Check cache
    cached = cache.get(cache_key)
    if cached:
        return cached

    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            response = await client.get(url)
            response.raise_for_status()

            # Extract main content using trafilatura
            content = trafilatura.extract(
                response.text,
                include_comments=False,
                include_tables=True,
                no_fallback=False,
            )

            if not content:
                content = ""

            # Cache content
            cache.set(cache_key, content)
            return content

    except Exception as e:
        print(f"Fetch error for '{url}': {e}")
        return ""


def url_normalize(url: str) -> str:
    """
    Normalize a URL for deduplication.

    Args:
        url: URL to normalize

    Returns:
        Normalized URL
    """
    parsed = urlparse(url)

    # Remove www. prefix
    netloc = parsed.netloc
    if netloc.startswith("www."):
        netloc = netloc[4:]

    # Remove trailing slash from path
    path = parsed.path.rstrip("/")

    # Reconstruct without fragment and query (usually)
    normalized = urlunparse(
        (parsed.scheme.lower(), netloc.lower(), path, "", "", "")  # Remove query and fragment
    )

    return normalized


async def batch_fetch_urls(urls: list[str], max_concurrent: int = 5) -> list[str]:
    """
    Fetch multiple URLs concurrently with rate limiting.

    Args:
        urls: List of URLs to fetch
        max_concurrent: Maximum concurrent requests

    Returns:
        List of extracted contents (in same order as input URLs)
    """
    semaphore = asyncio.Semaphore(max_concurrent)

    async def fetch_with_limit(url: str) -> str:
        async with semaphore:
            return await fetch_url(url)

    tasks = [fetch_with_limit(url) for url in urls]
    return await asyncio.gather(*tasks, return_exceptions=True)
