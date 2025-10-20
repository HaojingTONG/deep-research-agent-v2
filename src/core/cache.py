"""Disk-based cache for search results and fetched content."""

import os
from pathlib import Path
from diskcache import Cache


_cache_instance: Cache | None = None


def get_cache() -> Cache:
    """
    Get or create the global cache instance.

    Returns:
        DiskCache instance
    """
    global _cache_instance

    if _cache_instance is None:
        cache_dir = os.getenv("CACHE_DIR", "src/data/cache")
        cache_path = Path(cache_dir)
        cache_path.mkdir(parents=True, exist_ok=True)

        # Default TTL: 24 hours
        default_ttl = int(os.getenv("CACHE_TTL", "86400"))

        _cache_instance = Cache(
            str(cache_path),
            size_limit=1024 * 1024 * 1024,  # 1GB
            eviction_policy="least-recently-used",
        )

        # Set default TTL
        _cache_instance.default_ttl = default_ttl

    return _cache_instance


def clear_cache():
    """Clear all cached data."""
    cache = get_cache()
    cache.clear()


def get_cache_stats() -> dict:
    """
    Get cache statistics.

    Returns:
        Dictionary with cache size, hits, misses, etc.
    """
    cache = get_cache()

    return {
        "size": cache.volume(),
        "count": len(cache),
        "limit": cache.size_limit,
    }
