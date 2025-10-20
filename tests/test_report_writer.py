"""Tests for Report Writer Agent."""

import pytest
from unittest.mock import Mock, AsyncMock, patch

from src.agents.report_writer import (
    report_writer_node,
    create_report_prompt,
    revisit_links,
)


@pytest.fixture
def sample_findings():
    """Sample findings for testing."""
    return [
        {
            "title": "Quantum Computing Advances in 2024",
            "content": "Recent breakthroughs in quantum error correction have enabled more stable qubits...",
            "quality_score": 4.5,
            "source_url": "https://example.com/quantum-advances",
        },
        {
            "title": "Medical Applications of Quantum Computing",
            "content": "Quantum computers are being used to simulate protein folding and drug discovery...",
            "quality_score": 4.0,
            "source_url": "https://example.com/quantum-medical",
        },
    ]


@pytest.fixture
def sample_state(sample_findings):
    """Sample state with findings."""
    return {
        "run_id": "test-run-123",
        "topic": "Quantum Computing",
        "clarified_topic": "Recent advances in quantum computing and their applications",
        "evidence": sample_findings,
        "report_writer_revisit_links": False,
    }


def test_create_report_prompt(sample_findings):
    """Test prompt creation for report writing."""
    prompt = create_report_prompt(
        topic="Quantum Computing", findings=sample_findings, source_contents=None
    )

    # Verify prompt contains key elements
    assert "Quantum Computing" in prompt
    assert "Finding 1" in prompt
    assert "Finding 2" in prompt
    assert "Quantum Computing Advances in 2024" in prompt
    assert "Medical Applications of Quantum Computing" in prompt
    assert "Abstract" in prompt
    assert "Introduction" in prompt
    assert "References" in prompt
    assert "4.5/5" in prompt  # Quality score


def test_create_report_prompt_with_source_contents(sample_findings):
    """Test prompt creation with full source contents."""
    source_contents = {
        "https://example.com/quantum-advances": "Full article content about quantum advances...",
        "https://example.com/quantum-medical": "Full article about medical applications...",
    }

    prompt = create_report_prompt(
        topic="Quantum Computing", findings=sample_findings, source_contents=source_contents
    )

    # Verify source contents are included
    assert "Full Source Contents" in prompt
    assert "Full article content about quantum advances" in prompt
    assert "Full article about medical applications" in prompt


@pytest.mark.asyncio
async def test_revisit_links(sample_findings):
    """Test link revisiting and content fetching."""
    # Mock fetch_url
    with patch("src.agents.report_writer.fetch_url") as mock_fetch:
        mock_fetch.return_value = "Fetched content from URL"

        source_contents = await revisit_links(sample_findings)

        # Verify both URLs were fetched
        assert len(source_contents) == 2
        assert "https://example.com/quantum-advances" in source_contents
        assert "https://example.com/quantum-medical" in source_contents
        assert source_contents["https://example.com/quantum-advances"] == "Fetched content from URL"


@pytest.mark.asyncio
async def test_report_writer_node_without_revisit(sample_state):
    """Test report writer node without revisiting links."""
    # Mock the LLM
    mock_response = Mock()
    mock_response.content = """## Abstract

This report examines recent advances in quantum computing and their applications in medicine and finance.

## Introduction

Quantum computing has made significant progress in recent years...

## Technical Barriers

Current challenges include quantum decoherence and error rates...

## Potential Breakthroughs

Error correction techniques show promise...

## Applications in Medicine

Quantum computers are being used for drug discovery and protein folding simulations...

## Applications in Finance

Portfolio optimization and risk analysis are key applications...

## Future Outlook

Quantum computing is expected to mature over the next decade...

## References

1. [Quantum Computing Advances in 2024](https://example.com/quantum-advances)
2. [Medical Applications of Quantum Computing](https://example.com/quantum-medical)
"""
    mock_response.response_metadata = {
        "usage": {"input_tokens": 500, "output_tokens": 300}
    }

    with patch("src.agents.report_writer.get_llm") as mock_get_llm:
        mock_llm = AsyncMock()
        mock_llm.ainvoke = AsyncMock(return_value=mock_response)
        mock_get_llm.return_value = mock_llm

        result = await report_writer_node(sample_state)

        # Verify result contains final report
        assert "final_report_markdown" in result
        assert result["final_report_markdown"] is not None

        # Verify report structure
        report = result["final_report_markdown"]
        assert "## Abstract" in report
        assert "## Introduction" in report
        assert "## Technical Barriers" in report
        assert "## Applications in Medicine" in report
        assert "## Applications in Finance" in report
        assert "## Future Outlook" in report
        assert "## References" in report

        # Verify metadata
        assert "report_writer_elapsed_ms" in result
        assert "report_writer_tokens" in result
        assert result["report_writer_tokens"]["input_tokens"] == 500
        assert result["report_writer_tokens"]["output_tokens"] == 300


@pytest.mark.asyncio
async def test_report_writer_node_with_revisit():
    """Test report writer node with link revisiting."""
    state = {
        "run_id": "test-run-456",
        "topic": "AI",
        "clarified_topic": "Artificial Intelligence Applications",
        "evidence": [
            {
                "title": "AI in Healthcare",
                "content": "AI is transforming healthcare...",
                "score": 4.5,
                "url": "https://example.com/ai-health",
            }
        ],
        "report_writer_revisit_links": True,
    }

    mock_response = Mock()
    mock_response.content = "## Abstract\n\nAI report..."
    mock_response.response_metadata = {"usage": {"input_tokens": 100, "output_tokens": 50}}

    with patch("src.agents.report_writer.get_llm") as mock_get_llm, patch(
        "src.agents.report_writer.fetch_url"
    ) as mock_fetch:

        mock_llm = AsyncMock()
        mock_llm.ainvoke = AsyncMock(return_value=mock_response)
        mock_get_llm.return_value = mock_llm

        mock_fetch.return_value = "Full article content..."

        result = await report_writer_node(state)

        # Verify fetch_url was called
        mock_fetch.assert_called_once()

        # Verify result
        assert result["final_report_markdown"] is not None


@pytest.mark.asyncio
async def test_report_writer_node_error_handling():
    """Test error handling in report writer node."""
    state = {
        "run_id": "test-run-error",
        "topic": "Test",
        "evidence": [],
    }

    # Mock LLM to raise an error
    with patch("src.agents.report_writer.get_llm") as mock_get_llm:
        mock_llm = AsyncMock()
        mock_llm.ainvoke = AsyncMock(side_effect=Exception("LLM error"))
        mock_get_llm.return_value = mock_llm

        result = await report_writer_node(state)

        # Verify error is handled gracefully
        assert result["final_report_markdown"] is None
        assert "last_error" in result
        assert "LLM error" in result["last_error"]


def test_prompt_sections():
    """Test that all required sections are in the prompt template."""
    findings = [
        {
            "title": "Test Finding",
            "content": "Test content",
            "quality_score": 4.0,
            "source_url": "https://test.com",
        }
    ]

    prompt = create_report_prompt("Test Topic", findings)

    # Verify all required sections are mentioned
    required_sections = [
        "Abstract",
        "Introduction",
        "Technical Barriers",
        "Potential Breakthroughs",
        "Applications in Medicine",
        "Applications in Finance",
        "Future Outlook",
        "References",
    ]

    for section in required_sections:
        assert section in prompt, f"Section '{section}' not found in prompt"
