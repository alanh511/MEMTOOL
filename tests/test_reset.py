from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from memtool.cli import app


def test_reset_clears_indexed_state(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    (source_dir / "test.txt").write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    reset_result = runner.invoke(app, ["reset", "--yes"])
    assert reset_result.exit_code == 0
    assert "Reset complete." in reset_result.stdout

    status_result = runner.invoke(app, ["status"])
    assert status_result.exit_code == 0
    assert "Documents:           0" in status_result.stdout
    assert "Chunks:              0" in status_result.stdout
    assert "Errors:              0" in status_result.stdout
