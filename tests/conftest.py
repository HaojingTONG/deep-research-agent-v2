"""Pytest configuration and fixtures."""

import pytest
import os
from pathlib import Path


@pytest.fixture(scope="session")
def test_data_dir():
    """Get the test fixtures directory."""
    return Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session")
def sample_evidence(test_data_dir):
    """Load sample evidence fixture."""
    import json

    evidence_file = test_data_dir / "sample_evidence.json"
    with open(evidence_file) as f:
        return json.load(f)


@pytest.fixture(scope="function")
def mock_env(monkeypatch):
    """Set up mock environment variables for testing."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-api-key")
    monkeypatch.setenv("CACHE_DIR", "tests/data/cache")
    monkeypatch.setenv("AUDIT_LOG_DIR", "tests/data/runs")


@pytest.fixture(autouse=True)
def reset_cache():
    """Clear cache before each test."""
    from src.core.cache import clear_cache

    # Clear before test
    clear_cache()

    yield

    # Clear after test
    clear_cache()
