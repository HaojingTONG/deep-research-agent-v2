"""Report Writer Agent - generates academic-style final reports."""

import asyncio
from typing import Any
from datetime import datetime, timezone

from ..core.llm import get_llm
from ..core.tools import fetch_url
from ..core.logging import log_event
from .observability import log_agent_event


SYSTEM_PROMPT = """You are a professional research writer with expertise in producing clear, coherent academic-style research papers.

Your task is to synthesize research findings and source materials into a well-structured, comprehensive report that:
- Maintains factual accuracy and consistency
- Eliminates redundancy and repetitive information
- Integrates multiple sources seamlessly
- Uses appropriate academic tone and style
- Provides clear citations and references
- Follows a logical flow from introduction to conclusion

Focus on creating a cohesive narrative that demonstrates deep understanding of the topic while remaining accessible to informed readers."""


def create_report_prompt(
    topic: str,
    findings: list[dict[str, Any]],
    source_contents: dict[str, str] | None = None,
) -> str:
    """
    Create the prompt for report generation.

    Args:
        topic: Research topic
        findings: List of findings with title, content, quality_score, source_url
        source_contents: Optional dict mapping URLs to full extracted content

    Returns:
        Formatted prompt string
    """
    prompt = f"""# Research Topic
{topic}

# Findings Summary

Below are the key findings from the research process. Each finding has been scored for quality (0-5 scale):

"""

    # Add findings
    for i, finding in enumerate(findings, 1):
        title = finding.get("title", f"Finding {i}")
        content = finding.get("content", finding.get("snippet", ""))
        quality = finding.get("quality_score", finding.get("score", 0))
        url = finding.get("source_url", finding.get("url", ""))

        prompt += f"""## Finding {i}: {title}
**Quality Score:** {quality}/5
**Source:** {url}

{content}

---

"""

    # Add full source contents if available
    if source_contents:
        prompt += "\n# Full Source Contents\n\n"
        prompt += "The following are complete extracted contents from key sources:\n\n"

        for url, content in source_contents.items():
            if content:
                # Truncate very long content
                display_content = content[:5000]
                if len(content) > 5000:
                    display_content += f"\n\n[...truncated {len(content) - 5000} characters...]"

                prompt += f"""### Source: {url}

{display_content}

---

"""

    # Add instructions
    prompt += """
# Task

Write a comprehensive, well-structured research report in Markdown format with the following sections:

1. **Abstract** - A concise summary (150-250 words) of the entire report
2. **Introduction** - Background and context for the topic
3. **Technical Barriers** - Current challenges and limitations
4. **Potential Breakthroughs** - Emerging solutions and innovations
5. **Applications in Medicine** - Medical applications and implications
6. **Applications in Finance** - Financial applications and use cases
7. **Future Outlook** - Predictions and future directions
8. **References** - List all sources with hyperlinks

# Guidelines

- Use Markdown headers (##) for each section
- Integrate findings naturally without simply listing them
- Eliminate redundant information from multiple sources
- Maintain academic tone while being accessible
- Include inline citations like [1] or [Source Title](url)
- In the References section, list all sources with clickable links
- Aim for 1500-2500 words total
- Use bullet points, numbered lists, or tables where appropriate
- Ensure factual accuracy based on the provided sources

Begin writing the report now:
"""

    return prompt


async def revisit_links(findings: list[dict[str, Any]], max_concurrent: int = 3) -> dict[str, str]:
    """
    Revisit and fetch full content from finding URLs.

    Args:
        findings: List of findings with source_url
        max_concurrent: Maximum concurrent fetches

    Returns:
        Dictionary mapping URLs to extracted content
    """
    # Collect unique URLs
    urls = set()
    for finding in findings:
        url = finding.get("source_url") or finding.get("url")
        if url:
            urls.add(url)

    source_contents = {}

    # Fetch concurrently with semaphore
    semaphore = asyncio.Semaphore(max_concurrent)

    async def fetch_with_limit(url: str):
        async with semaphore:
            try:
                content = await fetch_url(url)
                if content:
                    source_contents[url] = content
            except Exception as e:
                # Log but don't fail
                print(f"Failed to fetch {url}: {e}")

    tasks = [fetch_with_limit(url) for url in urls]
    await asyncio.gather(*tasks, return_exceptions=True)

    return source_contents


async def report_writer_node(state: dict[str, Any]) -> dict[str, Any]:
    """
    Report Writer Agent node.

    Generates a comprehensive, structured final report based on research findings.

    Args:
        state: Current research state

    Returns:
        Updated state with final_report_markdown
    """
    run_id = state.get("run_id", "unknown")
    topic = state.get("clarified_topic") or state.get("topic", "Unknown Topic")

    log_agent_event("report_writer", "start", run_id=run_id)
    log_event("report_writer_start", {"topic": topic}, run_id=run_id)

    start_time = datetime.now(timezone.utc)

    try:
        # Get findings from evidence
        evidence = state.get("evidence", [])
        findings = []

        for item in evidence:
            # Convert Evidence objects or dicts to finding format
            if hasattr(item, "model_dump"):
                item_dict = item.model_dump()
            else:
                item_dict = item

            findings.append(
                {
                    "title": item_dict.get("title", ""),
                    "content": item_dict.get("content", "")[:1000],  # Truncate for prompt
                    "quality_score": item_dict.get("score", 0),
                    "source_url": item_dict.get("url", ""),
                }
            )

        # Check if we should revisit links
        revisit = state.get("report_writer_revisit_links", True)
        source_contents = {}

        if revisit and findings:
            log_event(
                "report_writer_fetching",
                {"num_urls": len(set(f["source_url"] for f in findings if f["source_url"]))},
                run_id=run_id,
            )

            source_contents = await revisit_links(findings)

            log_event(
                "report_writer_fetched",
                {"num_fetched": len(source_contents)},
                run_id=run_id,
            )

        # Create prompt
        prompt = create_report_prompt(topic, findings, source_contents if revisit else None)

        # Generate report using LLM
        # Adjust temperature based on quality
        avg_quality = sum(f.get("quality_score", 0) for f in findings) / max(len(findings), 1)
        temperature = 0.3 if avg_quality >= 4.0 else 0.5

        llm = get_llm(temperature=temperature)

        # Use invoke instead of ainvoke for non-streaming
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ]

        response = await llm.ainvoke(messages)

        final_report = response.content

        # Calculate elapsed time
        elapsed_ms = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000

        # Extract token usage if available
        tokens = {}
        if hasattr(response, "response_metadata"):
            usage = response.response_metadata.get("usage", {})
            tokens = {
                "input_tokens": usage.get("input_tokens", 0),
                "output_tokens": usage.get("output_tokens", 0),
            }

        log_event(
            "report_writer_complete",
            {
                "elapsed_ms": elapsed_ms,
                "report_length": len(final_report),
                **tokens,
            },
            run_id=run_id,
        )

        log_agent_event(
            "report_writer",
            "complete",
            metadata={
                "elapsed_ms": elapsed_ms,
                "report_length": len(final_report),
                "num_findings": len(findings),
            },
            run_id=run_id,
        )

        # Update state
        return {
            "final_report_markdown": final_report,
            "report_writer_elapsed_ms": elapsed_ms,
            "report_writer_tokens": tokens,
        }

    except Exception as e:
        log_agent_event(
            "report_writer",
            "error",
            metadata={"error": str(e), "error_type": type(e).__name__},
            run_id=run_id,
        )

        log_event(
            "report_writer_error",
            {"error": str(e), "error_type": type(e).__name__},
            run_id=run_id,
        )

        # Return empty report on error
        return {
            "final_report_markdown": None,
            "last_error": str(e),
            "error_type": "report_writer_error",
        }
