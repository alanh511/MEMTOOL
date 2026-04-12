from __future__ import annotations

from pathlib import Path
import os
import sqlite3

from memtool.models import ChunkPreview, DocumentInspection
from memtool.paths import normalize_document_path


def _build_preview(text: str, limit: int = 80) -> str:
    collapsed = " ".join(text.split())
    if len(collapsed) <= limit:
        return collapsed
    return collapsed[: limit - 3] + "..."


def inspect_documents(
    conn: sqlite3.Connection,
    target: Path,
    preview_limit: int = 5,
) -> list[DocumentInspection]:
    resolved_target = target.expanduser().resolve(strict=True)
    normalized_target = normalize_document_path(resolved_target)

    if resolved_target.is_dir():
        dir_prefix = normalized_target + os.sep
        rows = conn.execute(
            """
            SELECT path, status, file_hash, indexed_time
            FROM documents
            WHERE path = ? OR path LIKE ?
            ORDER BY path
            """,
            (normalized_target, f"{dir_prefix}%"),
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT path, status, file_hash, indexed_time
            FROM documents
            WHERE path = ?
            ORDER BY path
            """,
            (normalized_target,),
        ).fetchall()

    inspections: list[DocumentInspection] = []
    for row in rows:
        chunk_count = conn.execute(
            "SELECT COUNT(*) AS count FROM chunks c JOIN documents d ON d.id = c.document_id WHERE d.path = ?",
            (row["path"],),
        ).fetchone()["count"]
        searchable = (
            conn.execute(
                """
                SELECT COUNT(*) AS count
                FROM chunk_fts
                JOIN chunks c ON c.id = chunk_fts.rowid
                JOIN documents d ON d.id = c.document_id
                WHERE d.path = ?
                """,
                (row["path"],),
            ).fetchone()["count"]
            > 0
        )
        preview_rows = conn.execute(
            """
            SELECT c.chunk_index, c.text
            FROM chunks c
            JOIN documents d ON d.id = c.document_id
            WHERE d.path = ?
            ORDER BY c.chunk_index
            LIMIT ?
            """,
            (row["path"], preview_limit),
        ).fetchall()
        previews = [
            ChunkPreview(chunk_index=preview_row["chunk_index"], preview=_build_preview(preview_row["text"]))
            for preview_row in preview_rows
        ]
        inspections.append(
            DocumentInspection(
                path=row["path"],
                status=row["status"],
                file_hash=row["file_hash"],
                indexed_time=row["indexed_time"],
                chunk_count=chunk_count,
                searchable=searchable,
                chunk_previews=previews,
            )
        )

    return inspections
