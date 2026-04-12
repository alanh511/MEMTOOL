from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
import sqlite3

from memtool.chunker import chunk_text, is_large_rendered_content
from memtool.extractors import extract_text_content, get_format_details
from memtool.hasher import hash_file
from memtool.models import IndexingResult
from memtool.normalizer import normalize_text
from memtool.paths import normalize_document_path


def index_file(
    conn: sqlite3.Connection,
    path: Path,
    chunk_size: int,
    overlap: int,
    force: bool = False,
) -> IndexingResult:
    resolved_path = path.expanduser().resolve(strict=True)
    normalized_path = normalize_document_path(resolved_path)
    format_name, _ = get_format_details(resolved_path)
    file_hash = hash_file(resolved_path)

    existing = conn.execute(
        "SELECT id, file_hash FROM documents WHERE path = ?",
        (normalized_path,),
    ).fetchone()

    if existing and existing["file_hash"] == file_hash and not force:
        chunk_count = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM chunks c
            JOIN documents d ON d.id = c.document_id
            WHERE d.path = ?
            """,
            (normalized_path,),
        ).fetchone()["count"]
        rendered_chars = conn.execute(
            """
            SELECT COALESCE(SUM(c.char_count), 0) AS count
            FROM chunks c
            JOIN documents d ON d.id = c.document_id
            WHERE d.path = ?
            """,
            (normalized_path,),
        ).fetchone()["count"]
        return IndexingResult(
            action="skipped",
            path=str(resolved_path),
            normalized_path=normalized_path,
            format_name=format_name,
            rendered_chars=rendered_chars,
            chunk_count=chunk_count,
            chunk_size=chunk_size,
            chunk_overlap=overlap,
            large_content=is_large_rendered_content(rendered_chars, chunk_size),
        )

    raw_text = extract_text_content(resolved_path)
    normalized = normalize_text(raw_text)
    chunks = chunk_text(normalized, chunk_size, overlap)

    if existing:
        document_id = existing["id"]
        conn.execute("DELETE FROM chunks WHERE document_id = ?", (document_id,))
        conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))

    cursor = conn.execute(
        """
        INSERT INTO documents (
            path, filename, file_hash, file_size, modified_time, indexed_time, status, error_message
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            normalized_path,
            resolved_path.name,
            file_hash,
            resolved_path.stat().st_size,
            datetime.fromtimestamp(resolved_path.stat().st_mtime, UTC).isoformat(),
            datetime.now(UTC).isoformat(),
            "indexed",
            None,
        ),
    )
    document_id = cursor.lastrowid

    for chunk in chunks:
        cur = conn.execute(
            """
            INSERT INTO chunks (document_id, chunk_index, text, char_count)
            VALUES (?, ?, ?, ?)
            """,
            (document_id, chunk.chunk_index, chunk.text, len(chunk.text)),
        )
        _ = cur.lastrowid

    conn.commit()
    if existing and force:
        action = "reindexed"
    else:
        action = "updated" if existing else "indexed"
    return IndexingResult(
        action=action,
        path=str(resolved_path),
        normalized_path=normalized_path,
        format_name=format_name,
        rendered_chars=len(normalized),
        chunk_count=len(chunks),
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        large_content=is_large_rendered_content(len(normalized), chunk_size),
    )
