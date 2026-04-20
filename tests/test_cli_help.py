from __future__ import annotations

import pytest
from typer.testing import CliRunner

from memtool.cli import app


@pytest.mark.parametrize(
    ("command", "expected_text"),
    [
        ([], "A boring, local-first memory tool."),
        (["status", "--help"], "Show current document, chunk, and error counts."),
        (["search", "--help"], "Run exact search against indexed chunks."),
        (["inspect", "--help"], "Inspect indexed state for a file or directory."),
        (["pdf-compare", "--help"], "Compare the ordinary PDF path against the optional pymupdf4llm challenger."),
        (["doctor", "--help"], "Show resolved local state wiring and schema health."),
        (["verify", "--help"], "Check documents, chunks, and FTS state for integrity mismatches."),
        (["repair", "--help"], "Repair restorable index mismatches and rebuild derived FTS state."),
    ],
)
def test_help_text_is_consistent(command: list[str], expected_text: str) -> None:
    runner = CliRunner()

    result = runner.invoke(app, command or ["--help"])

    assert result.exit_code == 0
    assert expected_text in result.stdout
