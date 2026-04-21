from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
import sqlite3

from memtool.chat_diagnostics import analyze_chat_shape
from memtool.chunker import chunk_text, is_large_rendered_content
from memtool.extractors import extract_pdf_details, extract_text_content, get_format_details
from memtool.hasher import hash_file
from memtool.models import IndexingResult
from memtool.normalizer import normalize_text
from memtool.paths import normalize_document_path


def _upsert_document_record(
    conn: sqlite3.Connection,
    *,
    normalized_path: str,
    resolved_path: Path,
    file_hash: str,
    status: str,
    error_message: str | None,
) -> int:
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
            status,
            error_message,
        ),
    )
    return cursor.lastrowid


def index_file(
    conn: sqlite3.Connection,
    path: Path,
    chunk_size: int,
    overlap: int,
    max_file_size_bytes: int,
    max_rendered_chars: int,
    force: bool = False,
) -> IndexingResult:
    resolved_path = path.expanduser().resolve(strict=True)
    normalized_path = normalize_document_path(resolved_path)
    format_name, _ = get_format_details(resolved_path)
    file_hash = hash_file(resolved_path)
    file_size_bytes = resolved_path.stat().st_size

    existing = conn.execute(
        "SELECT id, file_hash, status, error_message FROM documents WHERE path = ?",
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
            status=existing["status"],
            rendered_chars=rendered_chars,
            original_rendered_chars=rendered_chars,
            chunk_count=chunk_count,
            chunk_size=chunk_size,
            chunk_overlap=overlap,
            large_content=is_large_rendered_content(rendered_chars, chunk_size),
            limit_applied=bool(existing["error_message"]),
            limit_reason=existing["error_message"] or "unchanged hash",
            file_size_bytes=file_size_bytes,
            chat_shape=None,
            conversation_blocks=None,
            timestamp_role_lines=False,
            extraction_label=None,
            extraction_detail=None,
            weak_extraction=False,
            extraction_engine=None,
            extraction_render_mode=None,
            path_label=None,
            path_detail=None,
            route_label=None,
            route_detail=None,
        )

    if file_size_bytes > max_file_size_bytes:
        limit_reason = (
            f"file size {file_size_bytes} bytes exceeds limit {max_file_size_bytes} bytes"
        )
        if existing:
            document_id = existing["id"]
            conn.execute("DELETE FROM chunks WHERE document_id = ?", (document_id,))
            conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))
        _upsert_document_record(
            conn,
            normalized_path=normalized_path,
            resolved_path=resolved_path,
            file_hash=file_hash,
            status="rejected",
            error_message=limit_reason,
        )
        conn.commit()
        return IndexingResult(
            action="rejected",
            path=str(resolved_path),
            normalized_path=normalized_path,
            format_name=format_name,
            status="rejected",
            rendered_chars=0,
            original_rendered_chars=0,
            chunk_count=0,
            chunk_size=chunk_size,
            chunk_overlap=overlap,
            large_content=False,
            limit_applied=True,
            limit_reason=limit_reason,
            file_size_bytes=file_size_bytes,
            chat_shape=None,
            conversation_blocks=None,
            timestamp_role_lines=False,
            extraction_label=None,
            extraction_detail=None,
            weak_extraction=False,
            extraction_engine=None,
            extraction_render_mode=None,
            path_label=None,
            path_detail=None,
            route_label=None,
            route_detail=None,
        )

    extraction_label = None
    extraction_detail = None
    weak_extraction = False
    extraction_engine = None
    extraction_render_mode = None
    path_label = None
    path_detail = None
    route_label = None
    route_detail = None
    if format_name == "pdf":
        pdf_details = extract_pdf_details(resolved_path)
        raw_text = pdf_details.text
        extraction_label = pdf_details.diagnostic_label
        extraction_detail = pdf_details.diagnostic_detail
        weak_extraction = pdf_details.weak_extraction
        extraction_engine = pdf_details.engine
        extraction_render_mode = pdf_details.render_mode
        path_label = pdf_details.path_label
        path_detail = pdf_details.path_detail
        route_label = pdf_details.route_label
        route_detail = pdf_details.route_detail
    else:
        raw_text = extract_text_content(resolved_path)
    normalized = normalize_text(raw_text)
    chat_diagnostics = analyze_chat_shape(normalized, format_name)
    original_rendered_chars = len(normalized)
    limit_reason = ""
    status = "indexed"
    if original_rendered_chars > max_rendered_chars:
        normalized = normalized[:max_rendered_chars]
        limit_reason = (
            f"rendered content truncated at {max_rendered_chars} chars from {original_rendered_chars}"
        )
        status = "indexed_partial"

    chunks = chunk_text(normalized, chunk_size, overlap)

    if existing:
        document_id = existing["id"]
        conn.execute("DELETE FROM chunks WHERE document_id = ?", (document_id,))
        conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))

    document_id = _upsert_document_record(
        conn,
        normalized_path=normalized_path,
        resolved_path=resolved_path,
        file_hash=file_hash,
        status=status,
        error_message=limit_reason or None,
    )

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
        status=status,
        rendered_chars=len(normalized),
        original_rendered_chars=original_rendered_chars,
        chunk_count=len(chunks),
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        large_content=is_large_rendered_content(len(normalized), chunk_size),
        limit_applied=bool(limit_reason),
        limit_reason=limit_reason,
        file_size_bytes=file_size_bytes,
        chat_shape=chat_diagnostics.chat_shape,
        conversation_blocks=chat_diagnostics.conversation_blocks,
        timestamp_role_lines=chat_diagnostics.timestamp_role_lines,
        extraction_label=extraction_label,
        extraction_detail=extraction_detail,
        weak_extraction=weak_extraction,
        extraction_engine=extraction_engine,
        extraction_render_mode=extraction_render_mode,
        path_label=path_label,
        path_detail=path_detail,
        route_label=route_label,
        route_detail=route_detail,
    )
