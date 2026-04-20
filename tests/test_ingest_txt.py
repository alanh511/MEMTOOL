from __future__ import annotations

from pathlib import Path

import sqlite3
from typer.testing import CliRunner

from memtool.cli import app
from memtool.config import AppConfig
import memtool.commands.ingest_cmd as ingest_cmd
import memtool.commands.reindex_cmd as reindex_cmd
import memtool.doctor as doctor_mod
import memtool.inspect as inspect_mod
from memtool.db import connect
from memtool.paths import get_db_path

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "formats"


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
    assert "(format=text, chunks=1, chars=19, chunking=800/120, shape=generic, lines=no timestamp/role)" in first_result.stdout
    assert "Files seen: 1" in first_result.stdout
    assert "Indexed:    1" in first_result.stdout
    assert "Chunks:     1" in first_result.stdout
    assert "Rendered:   19 char(s)" in first_result.stdout
    assert "Chunking:   size=800 overlap=120" in first_result.stdout
    assert "Limits:     file_size<=1000000 bytes rendered<=100000 chars" in first_result.stdout
    assert "Warnings:   0 large file(s)" in first_result.stdout
    assert "Chat:       0 chat-like file(s)" in first_result.stdout
    assert "Convos:     0 one conversation, 0 multi-block, 1 generic" in first_result.stdout
    assert "Summary: 1 file(s), 1 indexed, 0 updated, 0 skipped, 0 failed." in first_result.stdout

    second_result = runner.invoke(app, ["ingest", str(source_dir)])
    assert second_result.exit_code == 0
    assert "SKIPPED" in second_result.stdout
    assert "(unchanged hash, format=text, chunks=1, chars=19, chunking=800/120, shape=generic, lines=no timestamp/role)" in second_result.stdout
    assert "Skipped:    1" in second_result.stdout
    assert "Failed:     0" in second_result.stdout


def test_ingest_reports_warning_for_large_rendered_content(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    large_text = ("banana " * 600).strip()
    (source_dir / "large.txt").write_text(large_text, encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0

    result = runner.invoke(app, ["ingest", str(source_dir)])

    assert result.exit_code == 0
    assert "warning=large rendered content" in result.stdout
    assert "Warnings:   1 large file(s)" in result.stdout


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


def test_deleted_file_is_pruned_from_search_and_status(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    file_path = source_dir / "test.txt"
    file_path.write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    file_path.unlink()
    delete_result = runner.invoke(app, ["ingest", str(source_dir)])
    assert delete_result.exit_code == 0
    assert "Files seen: 0" in delete_result.stdout
    assert "Summary: 0 file(s), 0 indexed, 0 updated, 0 skipped, 0 failed." in delete_result.stdout

    search_result = runner.invoke(app, ["search", "banana"])
    assert search_result.exit_code == 0
    assert "Results: 0 hits." in search_result.stdout

    status_result = runner.invoke(app, ["status"])
    assert status_result.exit_code == 0
    assert "Documents:           0" in status_result.stdout
    assert "Chunks:              0" in status_result.stdout
    assert "Errors:              0" in status_result.stdout


def test_ingest_rejects_file_that_exceeds_size_limit(
    memtool_env: Path,
    tmp_path: Path,
    monkeypatch,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    file_path = source_dir / "too-big.txt"
    file_path.write_text("banana rocket zebra", encoding="utf-8")

    limited_config = lambda: AppConfig(max_file_size_bytes=10, max_rendered_chars=100000)
    monkeypatch.setattr(ingest_cmd, "AppConfig", limited_config)
    monkeypatch.setattr(reindex_cmd, "AppConfig", limited_config)
    monkeypatch.setattr(doctor_mod, "AppConfig", limited_config)
    monkeypatch.setattr(inspect_mod, "AppConfig", limited_config)

    assert runner.invoke(app, ["init"]).exit_code == 0

    result = runner.invoke(app, ["ingest", str(source_dir)])

    assert result.exit_code == 0
    assert "REJECTED" in result.stdout
    assert "exceeds limit 10 bytes" in result.stdout
    assert "Skipped:    1" in result.stdout

    inspect_result = runner.invoke(app, ["inspect", str(file_path)])
    assert inspect_result.exit_code == 0
    assert "Status:       rejected" in inspect_result.stdout
    assert "Status Note:  file size 19 bytes exceeds limit 10 bytes" in inspect_result.stdout
    assert "Searchable:   no" in inspect_result.stdout

    search_result = runner.invoke(app, ["search", "banana"])
    assert search_result.exit_code == 0
    assert "Results: 0 hits." in search_result.stdout


def test_ingest_reports_partial_render_when_render_limit_applies(
    memtool_env: Path,
    tmp_path: Path,
    monkeypatch,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    file_path = source_dir / "partial.txt"
    file_path.write_text("banana rocket zebra", encoding="utf-8")

    limited_config = lambda: AppConfig(max_file_size_bytes=1000000, max_rendered_chars=6)
    monkeypatch.setattr(ingest_cmd, "AppConfig", limited_config)
    monkeypatch.setattr(reindex_cmd, "AppConfig", limited_config)
    monkeypatch.setattr(doctor_mod, "AppConfig", limited_config)
    monkeypatch.setattr(inspect_mod, "AppConfig", limited_config)

    assert runner.invoke(app, ["init"]).exit_code == 0

    result = runner.invoke(app, ["ingest", str(source_dir)])

    assert result.exit_code == 0
    assert "INDEXED" in result.stdout
    assert "chars=6" in result.stdout
    assert "limit=rendered content truncated at 6 chars from 19" in result.stdout
    assert "Rendered:   6 char(s)" in result.stdout

    inspect_result = runner.invoke(app, ["inspect", str(file_path)])
    assert inspect_result.exit_code == 0
    assert "Status:       indexed_partial" in inspect_result.stdout
    assert "Status Note:  rendered content truncated at 6 chars from 19" in inspect_result.stdout
    assert "Rendered:     6 char(s)" in inspect_result.stdout

    doctor_result = runner.invoke(app, ["doctor"])
    assert doctor_result.exit_code == 0
    assert "Limits:       file_size<=1000000 bytes rendered<=6 chars" in doctor_result.stdout


def test_ingest_reports_mixed_chat_archive_shapes(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "archive"
    source_dir.mkdir()
    (source_dir / "chat.md").write_text(
        (FIXTURE_DIR / "markdown_chat.md").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    (source_dir / "chat.json").write_text(
        (FIXTURE_DIR / "json_chat_messages.json").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    (source_dir / "chat.csv").write_text(
        (FIXTURE_DIR / "csv_chat_messages.csv").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    (source_dir / "multi.txt").write_text(
        (FIXTURE_DIR / "text_chat_multi_block.txt").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    (source_dir / "notes.txt").write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0

    result = runner.invoke(app, ["ingest", str(source_dir)])

    assert result.exit_code == 0
    assert "chat.md" in result.stdout
    assert "shape=chat-like/one conversation" in result.stdout
    assert "chat.json" in result.stdout
    assert "chat.csv" in result.stdout
    assert "multi.txt" in result.stdout
    assert "shape=chat-like/multiple blocks (2)" in result.stdout
    assert "notes.txt" in result.stdout
    assert "shape=generic" in result.stdout
    assert "Chat:       4 chat-like file(s)" in result.stdout
    assert "Convos:     3 one conversation, 1 multi-block, 1 generic" in result.stdout
    assert "Archive:    large mixed archive summary enabled" in result.stdout
    assert "Formats:    csv=1 json=1 markdown=1 text=2" in result.stdout
    assert "Averages:" in result.stdout
