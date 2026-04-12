from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from memtool.cli import app
from memtool.paths import normalize_document_path


def test_search_returns_visible_match(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    file_path = source_dir / "test.txt"
    file_path.write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["search", "banana"])

    assert result.exit_code == 0
    assert "memtool search" in result.stdout
    assert f"Path:    {normalize_document_path(file_path)}" in result.stdout
    assert "Chunk:   0" in result.stdout
    assert "[banana]" in result.stdout
    assert "Summary: 1 hit(s)." in result.stdout


def test_search_handles_ordinary_punctuation_and_quotes(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    (source_dir / "test.txt").write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["search", 'banana "rocket'])

    assert result.exit_code == 0
    assert "[banana]" in result.stdout
    assert "[rocket]" in result.stdout


def test_search_rejects_query_without_searchable_tokens(memtool_env: Path) -> None:
    runner = CliRunner()
    assert runner.invoke(app, ["init"]).exit_code == 0

    result = runner.invoke(app, ["search", '""'])

    assert result.exit_code == 1
    assert "Search query must include at least one letter or number." in result.stdout
