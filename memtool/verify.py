from __future__ import annotations

import sqlite3

REQUIRED_FTS_TRIGGERS = ("chunks_ai", "chunks_ad", "chunks_au")


def get_verify_report(conn: sqlite3.Connection) -> dict[str, object]:
    document_count = conn.execute("SELECT COUNT(*) AS count FROM documents").fetchone()["count"]
    chunk_count = conn.execute("SELECT COUNT(*) AS count FROM chunks").fetchone()["count"]
    fts_count = conn.execute("SELECT COUNT(*) AS count FROM chunk_fts").fetchone()["count"]

    missing_document_rows = conn.execute(
        """
        SELECT COUNT(*) AS count
        FROM chunks c
        LEFT JOIN documents d ON d.id = c.document_id
        WHERE d.id IS NULL
        """
    ).fetchone()["count"]

    orphaned_fts_rows = conn.execute(
        """
        SELECT COUNT(*) AS count
        FROM chunk_fts
        LEFT JOIN chunks c ON c.id = chunk_fts.rowid
        WHERE c.id IS NULL
        """
    ).fetchone()["count"]

    missing_fts_rows = conn.execute(
        """
        SELECT COUNT(*) AS count
        FROM chunks c
        LEFT JOIN chunk_fts f ON f.rowid = c.id
        WHERE f.rowid IS NULL
        """
    ).fetchone()["count"]

    fts_integrity_ok = True
    fts_integrity_message = "ok"
    try:
        conn.execute("INSERT INTO chunk_fts(chunk_fts) VALUES ('integrity-check')")
    except sqlite3.DatabaseError as exc:
        fts_integrity_ok = False
        fts_integrity_message = str(exc)

    trigger_rows = conn.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'trigger'
        """
    ).fetchall()
    trigger_names = {row["name"] for row in trigger_rows}
    missing_triggers = [
        trigger_name
        for trigger_name in REQUIRED_FTS_TRIGGERS
        if trigger_name not in trigger_names
    ]

    healthy = (
        missing_document_rows == 0
        and orphaned_fts_rows == 0
        and missing_fts_rows == 0
        and chunk_count == fts_count
        and fts_integrity_ok
        and not missing_triggers
    )

    guidance: list[str] = []
    if healthy:
        guidance.append("No action needed.")
    else:
        if missing_fts_rows or orphaned_fts_rows or chunk_count != fts_count:
            guidance.append("Run `memtool repair` to rebuild FTS from stored chunks, or `memtool reindex <path>` for affected content.")
        if not fts_integrity_ok:
            guidance.append("Run `memtool repair` first; use `memtool reset --yes` if FTS integrity still cannot be trusted.")
        if missing_triggers:
            guidance.append("Run `memtool repair` to restore required FTS triggers before trusting new indexing work.")
        if missing_document_rows:
            guidance.append("Run `memtool reset --yes` if document/chunk links are no longer trustworthy; repair will not recreate missing documents.")
        guidance.append("Re-run `memtool verify` after corrective action.")

    return {
        "healthy": healthy,
        "documents": document_count,
        "chunks": chunk_count,
        "fts_rows": fts_count,
        "missing_document_rows": missing_document_rows,
        "missing_fts_rows": missing_fts_rows,
        "orphaned_fts_rows": orphaned_fts_rows,
        "fts_integrity_ok": fts_integrity_ok,
        "fts_integrity_message": fts_integrity_message,
        "missing_triggers": missing_triggers,
        "guidance": guidance,
    }
