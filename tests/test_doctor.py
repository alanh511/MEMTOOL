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
    assert "DB Exists:    yes" in result.stdout
    assert "Log Exists:   no" in result.stdout
    assert "Initialized:  no" in result.stdout
    assert "Trigger chunks_ai: no" in result.stdout
    assert "Trigger Health: degraded" in result.stdout
    assert "Chunking:     size=800 overlap=120" in result.stdout
    assert "Chunk Warn:   rendered >= 3200 char(s)" in result.stdout
    assert "Limits:       file_size<=1000000 bytes rendered<=100000 chars" in result.stdout
    assert "Preview:      first 5 chunk(s), 80 char(s) each" in result.stdout
    assert "Formats:      .txt, .md, .json, .csv, .pdf" in result.stdout
    assert "Documents:    0" in result.stdout
    assert "Last Ingest:  none" in result.stdout
    assert "Summary: initialized=no, trigger_health=degraded, documents=0, chunks=0, errors=0." in result.stdout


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
    assert "Trigger Health: healthy" in result.stdout
    assert "Chunk Warn:   rendered >= 3200 char(s)" in result.stdout
    assert "Limits:       file_size<=1000000 bytes rendered<=100000 chars" in result.stdout
    assert "Preview:      first 5 chunk(s), 80 char(s) each" in result.stdout
    assert "Archive:      small archive" in result.stdout
    assert "Formats Seen: .txt=1" in result.stdout
    assert "Documents:    1" in result.stdout
    assert "Chunks:       1" in result.stdout
    assert "Last Ingest:  seen=1 indexed=1 updated=0 skipped=0 failed=0" in result.stdout
    assert "Summary: initialized=yes, trigger_health=healthy, documents=1, chunks=1, errors=0." in result.stdout


def test_doctor_reports_large_archive_scale_and_format_breakdown(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    (source_dir / "a.txt").write_text("banana", encoding="utf-8")
    (source_dir / "b.txt").write_text("rocket", encoding="utf-8")
    (source_dir / "c.md").write_text("# Intro\nbanana", encoding="utf-8")
    (source_dir / "d.json").write_text('[{"timestamp":"2026-04-13T09:10:00","role":"user","content":"banana"}]', encoding="utf-8")
    (source_dir / "e.csv").write_text("timestamp,role,content\n2026-04-13,user,banana\n", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["doctor"])

    assert result.exit_code == 0
    assert "Archive:      large archive" in result.stdout
    assert "Formats Seen:" in result.stdout
    assert ".txt=2" in result.stdout
    assert ".md=1" in result.stdout
    assert ".json=1" in result.stdout
    assert ".csv=1" in result.stdout
