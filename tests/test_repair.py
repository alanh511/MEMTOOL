from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from memtool.cli import app
from memtool.command_utils import resolve_db_path_or_exit
from memtool.db import connect


def test_repair_restores_triggers_and_rebuilds_fts(memtool_env: Path, tmp_path: Path) -> None:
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

    repair_result = runner.invoke(app, ["repair"])
    verify_result = runner.invoke(app, ["verify"])

    assert repair_result.exit_code == 0
    assert "memtool repair" in repair_result.stdout
    assert "Restored Triggers:   chunks_ai" in repair_result.stdout
    assert "Rebuilt FTS:         yes" in repair_result.stdout
    assert "After Integrity:     healthy" in repair_result.stdout
    assert "Results:             healthy" in repair_result.stdout
    assert "Summary: repair=complete, triggers_restored=1, rebuilt_fts=yes." in repair_result.stdout

    assert verify_result.exit_code == 0
    assert "Integrity:           healthy" in verify_result.stdout


def test_repair_reports_unresolved_document_link_damage(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    (source_dir / "test.txt").write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    conn = connect(resolve_db_path_or_exit())
    conn.execute("PRAGMA foreign_keys = OFF;")
    conn.execute("DELETE FROM documents")
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.commit()
    conn.close()

    result = runner.invoke(app, ["repair"])

    assert result.exit_code == 1
    assert "memtool repair" in result.stdout
    assert "After Integrity:     mismatch detected" in result.stdout
    assert "Results:             mismatch detected" in result.stdout
    assert "Run `memtool reset --yes` if document/chunk links are no longer trustworthy; repair will not recreate missing documents." in result.stdout
    assert "Summary: repair=partial, triggers_restored=0, rebuilt_fts=no." in result.stdout
