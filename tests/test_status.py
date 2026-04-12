from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from memtool.cli import app


def test_status_reports_documents_chunks_and_errors(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    (source_dir / "test.txt").write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["status"])

    assert result.exit_code == 0
    assert "memtool status" in result.stdout
    assert "Documents:           1" in result.stdout
    assert "Chunks:              1" in result.stdout
    assert "Errors:              0" in result.stdout
    assert "Summary: documents=1, chunks=1, errors=0." in result.stdout
