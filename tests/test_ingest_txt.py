from __future__ import annotations

from pathlib import Path

import sqlite3
from typer.testing import CliRunner

from memtool.cli import app
from memtool.db import connect
from memtool.paths import get_db_path


def test_ingest_txt_indexes_and_skips_unchanged_file(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    (source_dir / "test.txt").write_text("banana rocket zebra", encoding="utf-8")

    init_result = runner.invoke(app, ["init"])
    assert init_result.exit_code == 0

    first_result = runner.invoke(app, ["ingest", str(source_dir)])
    assert first_result.exit_code == 0
    assert "INDEXED" in first_result.stdout
    assert "Files seen: 1" in first_result.stdout
    assert "Indexed:    1" in first_result.stdout

    second_result = runner.invoke(app, ["ingest", str(source_dir)])
    assert second_result.exit_code == 0
    assert "SKIPPED" in second_result.stdout
    assert "Skipped:    1" in second_result.stdout
    assert "Failed:     0" in second_result.stdout


def test_empty_text_update_removes_searchable_hits(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    file_path = source_dir / "test.txt"
    file_path.write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    file_path.write_text("   \n\t", encoding="utf-8")
    update_result = runner.invoke(app, ["ingest", str(source_dir)])
    assert update_result.exit_code == 0
    assert "UPDATED" in update_result.stdout

    search_result = runner.invoke(app, ["search", "banana"])
    assert search_result.exit_code == 0
    assert "Results: 0 hits." in search_result.stdout


def test_path_normalization_prevents_duplicate_logical_documents(
    memtool_env: Path,
    tmp_path: Path,
    monkeypatch,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    (source_dir / "test.txt").write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0

    monkeypatch.chdir(tmp_path)
    relative_result = runner.invoke(app, ["ingest", "docs"])
    assert relative_result.exit_code == 0

    absolute_result = runner.invoke(app, ["ingest", str(source_dir.resolve())])
    assert absolute_result.exit_code == 0
    assert "SKIPPED" in absolute_result.stdout

    conn = connect(get_db_path())
    row = conn.execute("SELECT COUNT(*) AS count FROM documents").fetchone()
    conn.close()

    assert row["count"] == 1


def test_changed_file_remains_searchable_under_normalized_identity(
    memtool_env: Path,
    tmp_path: Path,
    monkeypatch,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    file_path = source_dir / "test.txt"
    file_path.write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0

    monkeypatch.chdir(tmp_path)
    assert runner.invoke(app, ["ingest", "docs"]).exit_code == 0

    file_path.write_text("kiwi rocket zebra", encoding="utf-8")
    update_result = runner.invoke(app, ["ingest", str(source_dir.resolve())])
    assert update_result.exit_code == 0
    assert "UPDATED" in update_result.stdout

    kiwi_result = runner.invoke(app, ["search", "kiwi"])
    banana_result = runner.invoke(app, ["search", "banana"])

    assert kiwi_result.exit_code == 0
    assert "[kiwi]" in kiwi_result.stdout
    assert banana_result.exit_code == 0
    assert "Results: 0 hits." in banana_result.stdout
