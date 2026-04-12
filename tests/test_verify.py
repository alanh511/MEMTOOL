from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from memtool.cli import app
from memtool.command_utils import resolve_db_path_or_exit
from memtool.db import connect


def test_verify_reports_healthy_index_state(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    (source_dir / "test.txt").write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["verify"])

    assert result.exit_code == 0
    assert "memtool verify" in result.stdout
    assert "Documents:           1" in result.stdout
    assert "Chunks:              1" in result.stdout
    assert "FTS Rows:            1" in result.stdout
    assert "Missing Triggers:    none" in result.stdout
    assert "FTS Integrity:       ok" in result.stdout
    assert "Integrity:           healthy" in result.stdout
    assert "- No action needed." in result.stdout
    assert "Results:             healthy" in result.stdout
    assert "Summary: integrity=healthy, documents=1, chunks=1, fts_rows=1." in result.stdout


def test_verify_reports_mismatch_and_guidance(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    (source_dir / "test.txt").write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    conn = connect(resolve_db_path_or_exit())
    document_row = conn.execute("SELECT id FROM documents LIMIT 1").fetchone()
    assert document_row is not None
    conn.execute("DROP TRIGGER chunks_ai")
    conn.execute(
        """
        INSERT INTO chunks (document_id, chunk_index, text, char_count)
        VALUES (?, ?, ?, ?)
        """,
        (document_row["id"], 99, "missing fts row", 15),
    )
    conn.commit()
    conn.close()

    result = runner.invoke(app, ["verify"])

    assert result.exit_code == 1
    assert "Missing Triggers:    chunks_ai" in result.stdout
    assert "FTS Integrity:" in result.stdout
    assert "Integrity:           mismatch detected" in result.stdout
    assert "Results:             mismatch detected" in result.stdout
    assert "Run `memtool repair` to restore required FTS triggers before trusting new indexing work." in result.stdout
    assert "Re-run `memtool verify` after corrective action." in result.stdout
