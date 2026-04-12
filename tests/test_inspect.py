from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from memtool.cli import app
from memtool.paths import normalize_document_path


def test_inspect_file_shows_document_state(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    file_path = source_dir / "test.txt"
    file_path.write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["inspect", str(file_path)])

    assert result.exit_code == 0
    assert "memtool inspect" in result.stdout
    assert "Documents: 1" in result.stdout
    assert f"Path:         {normalize_document_path(file_path)}" in result.stdout
    assert "Status:       indexed" in result.stdout
    assert "Chunks:       1" in result.stdout
    assert "Searchable:   yes" in result.stdout
    assert "Chunk 0:" in result.stdout
    assert "Summary: 1 document(s)." in result.stdout


def test_inspect_directory_lists_matching_documents(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    (source_dir / "a.txt").write_text("alpha beta", encoding="utf-8")
    (source_dir / "b.txt").write_text("gamma delta", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["inspect", str(source_dir)])

    assert result.exit_code == 0
    assert "Documents: 2" in result.stdout
    assert "a.txt" in result.stdout
    assert "b.txt" in result.stdout
    assert "Summary: 2 document(s)." in result.stdout
