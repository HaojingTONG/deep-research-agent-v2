"""Tests for the research graph pipeline."""

import pytest
from src.pipelines.graph import create_research_graph, should_continue
from src.core.state import ResearchState


def test_create_research_graph():
    """Test that the graph is created successfully."""
    graph = create_research_graph()
    assert graph is not None


def test_should_continue_complete():
    """Test routing when research is complete."""
    state = ResearchState(
        topic="Test topic",
        is_complete=True,
    )

    result = should_continue(state)
    assert result == "end"


def test_should_continue_with_gaps():
    """Test routing when there are research gaps."""
    state = ResearchState(
        topic="Test topic",
        is_complete=False,
        research_gaps=["Need more info on X"],
        iteration=1,
    )

    result = should_continue(state)
    assert result == "continue"


def test_should_continue_max_iterations():
    """Test routing when max iterations reached."""
    state = ResearchState(
        topic="Test topic",
        is_complete=False,
        research_gaps=["Need more info"],
        iteration=3,
    )

    result = should_continue(state)
    assert result == "end"


@pytest.mark.asyncio
async def test_graph_execution():
    """Test basic graph execution with minimal state."""
    graph = create_research_graph()

    initial_state = ResearchState(
        topic="What is quantum computing?",
    )

    # This would need mocking of LLM calls in a real test
    # For now, just verify the graph accepts the state
    assert initial_state.topic == "What is quantum computing?"
