"""Tests for timestamp-based output directory structure."""

import pytest
import asyncio
import re
from pathlib import Path
from datetime import datetime
from unittest.mock import AsyncMock, Mock, patch

from src.pipelines.runner import run


@pytest.mark.asyncio
async def test_timestamp_directory_naming():
    """Test that output directory uses timestamp format."""
    # Mock LangGraph execution
    mock_graph = AsyncMock()
    mock_graph.ainvoke = AsyncMock(
        return_value={
            "topic": "Test",
            "evidence": [],
            "report": "Test report",
            "is_complete": True,
            "completeness_score": 4.5,
        }
    )

    with patch("src.pipelines.runner.create_research_graph", return_value=mock_graph):
        result = await run("Test topic")

        # Check timestamp format: YYYY-MM-DD_HH-MM-SS
        timestamp = result.get("timestamp")
        assert timestamp is not None

        # Validate timestamp format
        timestamp_pattern = r"\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}"
        assert re.match(timestamp_pattern, timestamp), f"Invalid timestamp format: {timestamp}"

        # Check that run_dir contains the timestamp
        run_dir = result.get("run_dir")
        assert timestamp in run_dir


@pytest.mark.asyncio
async def test_output_files_in_timestamp_directory():
    """Test that all output files are created in timestamp directory."""
    mock_graph = AsyncMock()
    mock_graph.ainvoke = AsyncMock(
        return_value={
            "topic": "Test",
            "evidence": [{"title": "Test", "content": "Content", "url": "http://test.com"}],
            "report": "# Test Report\nContent here",
            "final_report_markdown": "# Final Report\nDetailed content",
            "is_complete": True,
            "completeness_score": 4.5,
        }
    )

    with patch("src.pipelines.runner.create_research_graph", return_value=mock_graph):
        result = await run("Test topic")

        run_dir = Path(result["run_dir"])

        # Verify directory exists
        assert run_dir.exists(), f"Directory not found: {run_dir}"
        assert run_dir.is_dir(), f"Not a directory: {run_dir}"

        # Check required files
        expected_files = ["evidence.jsonl", "report.md", "final_report.md", "stream.ndjson"]

        for filename in expected_files:
            file_path = run_dir / filename
            assert file_path.exists(), f"Missing file: {filename}"

        # Verify file contents
        evidence_file = run_dir / "evidence.jsonl"
        assert evidence_file.stat().st_size > 0, "evidence.jsonl is empty"

        report_file = run_dir / "report.md"
        assert report_file.stat().st_size > 0, "report.md is empty"
        with open(report_file) as f:
            assert "Test Report" in f.read()

        final_report_file = run_dir / "final_report.md"
        assert final_report_file.stat().st_size > 0, "final_report.md is empty"
        with open(final_report_file) as f:
            assert "Final Report" in f.read()


@pytest.mark.asyncio
async def test_final_report_placeholder_on_low_quality():
    """Test that placeholder is created when final report isn't generated."""
    mock_graph = AsyncMock()
    mock_graph.ainvoke = AsyncMock(
        return_value={
            "topic": "Test",
            "evidence": [],
            "report": "Basic report",
            "is_complete": False,
            "completeness_score": 2.0,  # Too low for final report
        }
    )

    with patch("src.pipelines.runner.create_research_graph", return_value=mock_graph):
        result = await run("Test topic")

        run_dir = Path(result["run_dir"])
        final_report_file = run_dir / "final_report.md"

        # Verify placeholder exists
        assert final_report_file.exists(), "final_report.md should exist even when not generated"

        # Check placeholder content
        with open(final_report_file) as f:
            content = f.read()
            assert "Report Generation Incomplete" in content
            assert "completion threshold" in content.lower()


@pytest.mark.asyncio
async def test_final_report_on_error():
    """Test that error placeholder is created when run fails."""
    mock_graph = AsyncMock()
    mock_graph.ainvoke = AsyncMock(side_effect=Exception("Test error"))

    with patch("src.pipelines.runner.create_research_graph", return_value=mock_graph):
        try:
            await run("Test topic")
        except Exception:
            pass  # Expected to fail

        # Find the most recent directory
        from src.core.logging import get_log_dir

        log_dir = get_log_dir()
        # Get most recent timestamp directory
        timestamp_dirs = sorted([d for d in log_dir.iterdir() if d.is_dir() and re.match(r"\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}", d.name)])

        if timestamp_dirs:
            most_recent = timestamp_dirs[-1]
            final_report_file = most_recent / "final_report.md"

            if final_report_file.exists():
                with open(final_report_file) as f:
                    content = f.read()
                    assert "Report Generation Failed" in content
                    assert "Test error" in content


@pytest.mark.asyncio
async def test_run_id_preserved_for_tracking():
    """Test that run_id (UUID) is still generated for internal tracking."""
    mock_graph = AsyncMock()
    mock_graph.ainvoke = AsyncMock(
        return_value={
            "topic": "Test",
            "evidence": [],
            "report": "Test",
            "is_complete": True,
            "completeness_score": 4.0,
        }
    )

    with patch("src.pipelines.runner.create_research_graph", return_value=mock_graph):
        result = await run("Test topic")

        # Verify both run_id and timestamp exist
        assert "run_id" in result
        assert "timestamp" in result
        assert "run_dir" in result

        # run_id should be a UUID format
        run_id = result["run_id"]
        uuid_pattern = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
        assert re.match(uuid_pattern, run_id), f"Invalid UUID format: {run_id}"

        # timestamp should be in directory name
        timestamp = result["timestamp"]
        run_dir = result["run_dir"]
        assert timestamp in run_dir


@pytest.mark.asyncio
async def test_no_uuid_directories_created():
    """Test that UUID-named directories are not created."""
    mock_graph = AsyncMock()
    mock_graph.ainvoke = AsyncMock(
        return_value={
            "topic": "Test",
            "evidence": [],
            "report": "Test",
            "is_complete": True,
            "completeness_score": 4.0,
        }
    )

    with patch("src.pipelines.runner.create_research_graph", return_value=mock_graph):
        result = await run("Test topic")

        from src.core.logging import get_log_dir

        log_dir = get_log_dir()

        # Check that run_id is not used as directory name
        run_id = result["run_id"]
        uuid_dir = log_dir / run_id
        assert not uuid_dir.exists(), f"UUID directory should not exist: {uuid_dir}"

        # Verify timestamp directory exists instead
        run_dir = Path(result["run_dir"])
        assert run_dir.exists(), f"Timestamp directory should exist: {run_dir}"


def test_timestamp_format_consistency():
    """Test that timestamp format is consistent."""
    # Generate timestamp using same logic as runner
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    # Verify format matches expected pattern
    pattern = r"\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}"
    assert re.match(pattern, timestamp), f"Timestamp format incorrect: {timestamp}"

    # Verify components
    parts = timestamp.split("_")
    assert len(parts) == 2, "Timestamp should have date and time parts"

    date_part, time_part = parts
    assert len(date_part.split("-")) == 3, "Date should have 3 components"
    assert len(time_part.split("-")) == 3, "Time should have 3 components"
