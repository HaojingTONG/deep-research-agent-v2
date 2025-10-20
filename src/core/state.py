"""Research state schema for LangGraph."""

from typing import Annotated, Any
from pydantic import BaseModel, Field
from langgraph.graph import add_messages


class Evidence(BaseModel):
    """A piece of evidence from a source."""

    query: str = Field(description="Search query that found this evidence")
    url: str = Field(description="Source URL")
    title: str = Field(default="", description="Page title")
    content: str = Field(description="Extracted content")
    score: float | None = Field(default=None, description="Quality score 0-5")
    sources: list[str] = Field(default_factory=list, description="URLs if aligned from multiple")


class ResearchState(BaseModel):
    """State for the research graph."""

    # Input
    topic: str = Field(description="Original research topic")
    run_id: str | None = Field(default=None, description="Unique run identifier")

    # Clarification
    clarified_topic: str | None = Field(default=None, description="Refined research topic")
    research_questions: list[str] = Field(
        default_factory=list, description="Specific questions to answer"
    )

    # Planning
    search_queries: list[str] = Field(default_factory=list, description="Search queries to execute")
    research_strategy: str | None = Field(default=None, description="Research approach")

    # Acquisition & Scoring
    evidence: list[Evidence] = Field(default_factory=list, description="Collected evidence")

    # Alignment
    is_aligned: bool = Field(default=False, description="Whether evidence has been aligned")

    # Synthesis
    report: str | None = Field(default=None, description="Generated research report")

    # Evaluation
    is_complete: bool = Field(default=False, description="Whether research is complete")
    completeness_score: float = Field(default=0.0, description="Completeness percentage")
    research_gaps: list[str] = Field(default_factory=list, description="Identified research gaps")

    # Error handling
    last_error: str | None = Field(default=None, description="Last error message")
    error_type: str | None = Field(default=None, description="Error type for recovery")
    failed_node: str | None = Field(default=None, description="Node that failed")
    recovery_actions: list[str] = Field(default_factory=list, description="Recovery actions taken")
    should_retry: bool = Field(default=False, description="Whether to retry failed operation")

    # Metadata
    iteration: int = Field(default=0, description="Research iteration count")

    class Config:
        arbitrary_types_allowed = True


# For message-based state (if using chat messages)
class MessagesState(BaseModel):
    """Alternative state schema using messages."""

    messages: Annotated[list, add_messages] = Field(default_factory=list)
    research_state: ResearchState = Field(default_factory=ResearchState)

    class Config:
        arbitrary_types_allowed = True
