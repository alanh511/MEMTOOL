from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from memtool.cli import app


def test_reindex_file_forces_rebuild_and_updates_search(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    file_path = source_dir / "test.txt"
    file_path.write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    file_path.write_text("kiwi rocket zebra", encoding="utf-8")
    result = runner.invoke(app, ["reindex", str(file_path)])

    assert result.exit_code == 0
    assert "memtool reindex" in result.stdout
    assert "Reindexed:" in result.stdout
    assert "Summary: 1 file(s), 1 reindexed, 0 indexed, 0 updated." in result.stdout

    kiwi_result = runner.invoke(app, ["search", "kiwi"])
    banana_result = runner.invoke(app, ["search", "banana"])

    assert "[kiwi]" in kiwi_result.stdout
    assert "Results: 0 hits." in banana_result.stdout


def test_reindex_directory_rebuilds_files(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    (source_dir / "a.txt").write_text("alpha beta", encoding="utf-8")
    (source_dir / "b.txt").write_text("gamma delta", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["reindex", str(source_dir)])

    assert result.exit_code == 0
    assert "memtool reindex" in result.stdout
    assert "Files seen: 2" in result.stdout
    assert "Reindexed:  2" in result.stdout
    assert "Summary: 2 file(s), 2 reindexed, 0 indexed, 0 updated." in result.stdout
