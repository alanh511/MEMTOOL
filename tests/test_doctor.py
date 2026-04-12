from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from memtool.cli import app


def test_doctor_reports_paths_and_uninitialized_state(memtool_env: Path) -> None:
    runner = CliRunner()

    result = runner.invoke(app, ["doctor"])

    assert result.exit_code == 0
    assert "memtool doctor" in result.stdout
    assert "App Dir:" in result.stdout
    assert "DB Path:" in result.stdout
    assert "Log Path:" in result.stdout
    assert "Initialized:  no" in result.stdout
    assert "Trigger chunks_ai: no" in result.stdout
    assert "Documents:    0" in result.stdout
    assert "Summary: initialized=no, documents=0, chunks=0, errors=0." in result.stdout


def test_doctor_reports_initialized_schema_and_counts(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    (source_dir / "test.txt").write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["doctor"])

    assert result.exit_code == 0
    assert "Initialized:  yes" in result.stdout
    assert "Trigger chunks_ai: yes" in result.stdout
    assert "Trigger chunks_ad: yes" in result.stdout
    assert "Trigger chunks_au: yes" in result.stdout
    assert "Documents:    1" in result.stdout
    assert "Chunks:       1" in result.stdout
    assert "Summary: initialized=yes, documents=1, chunks=1, errors=0." in result.stdout
