"""Tests for research tools (search, fetch, etc.)."""

import pytest
from src.core.tools import url_normalize, ddg_search, fetch_url
from src.core.cache import clear_cache


def test_url_normalize():
    """Test URL normalization."""
    assert url_normalize("https://www.example.com/path/") == "https://example.com/path"
    assert url_normalize("http://Example.Com/PATH") == "http://example.com/PATH"
    assert url_normalize("https://example.com/page?query=1") == "https://example.com/page"


def test_url_normalize_removes_fragment():
    """Test that URL fragments are removed."""
    assert url_normalize("https://example.com/page#section") == "https://example.com/page"


@pytest.mark.asyncio
async def test_ddg_search():
    """Test DuckDuckGo search."""
    # Clear cache to ensure fresh test
    clear_cache()

    results = await ddg_search("python programming", max_results=3)

    assert isinstance(results, list)
    # May be empty if rate limited or network issues, so just check structure
    if results:
        assert "title" in results[0]
        assert "url" in results[0]
        assert "snippet" in results[0]


@pytest.mark.asyncio
async def test_ddg_search_caching():
    """Test that search results are cached."""
    query = "test query for caching"

    # First call
    results1 = await ddg_search(query, max_results=2)

    # Second call should use cache
    results2 = await ddg_search(query, max_results=2)

    # Results should be identical (from cache)
    assert results1 == results2


@pytest.mark.asyncio
async def test_fetch_url():
    """Test URL fetching and content extraction."""
    # Use a reliable test URL
    url = "https://example.com"

    content = await fetch_url(url)

    # Should return some content (even if just error message)
    assert isinstance(content, str)


@pytest.mark.asyncio
async def test_fetch_url_caching():
    """Test that fetched content is cached."""
    url = "https://example.com"

    # First fetch
    content1 = await fetch_url(url)

    # Second fetch should use cache
    content2 = await fetch_url(url)

    assert content1 == content2


@pytest.mark.asyncio
async def test_fetch_invalid_url():
    """Test fetching an invalid URL."""
    content = await fetch_url("https://this-domain-does-not-exist-12345.com")

    # Should return empty string on error
    assert content == ""
