from __future__ import annotations

from pathlib import Path
import os
import sqlite3

from memtool.chat_diagnostics import analyze_chat_shape
from memtool.config import AppConfig
from memtool.chunker import is_large_rendered_content
from memtool.extractors import extract_pdf_details, get_format_details
from memtool.models import ChunkPreview, DocumentInspection
from memtool.paths import normalize_document_path


PREVIEW_CHAR_LIMIT = 80


def _build_preview(text: str, limit: int = PREVIEW_CHAR_LIMIT) -> tuple[str, bool]:
    collapsed = " ".join(text.split())
    if len(collapsed) <= limit:
        return collapsed, False
    return collapsed[: limit - 3] + "...", True


def _reconstruct_document_text(chunk_rows: list[sqlite3.Row], overlap: int) -> str:
    if not chunk_rows:
        return ""

    parts = [chunk_rows[0]["text"]]
    for chunk_row in chunk_rows[1:]:
        text = chunk_row["text"]
        if overlap > 0 and len(text) > overlap:
            parts.append(text[overlap:])
        else:
            parts.append(text)
    return "".join(parts)


def inspect_documents(
    conn: sqlite3.Connection,
    target: Path,
    preview_limit: int = 5,
) -> list[DocumentInspection]:
    config = AppConfig()
    resolved_target = target.expanduser().resolve(strict=True)
    normalized_target = normalize_document_path(resolved_target)

    if resolved_target.is_dir():
        dir_prefix = normalized_target + os.sep
        rows = conn.execute(
            """
            SELECT path, filename, status, file_hash, indexed_time
                   , file_size, error_message
            FROM documents
            WHERE path = ? OR path LIKE ?
            ORDER BY path
            """,
            (normalized_target, f"{dir_prefix}%"),
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT path, filename, status, file_hash, indexed_time
                   , file_size, error_message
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
        rendered_chars = conn.execute(
            """
            SELECT COALESCE(SUM(c.char_count), 0) AS count
            FROM chunks c
            JOIN documents d ON d.id = c.document_id
            WHERE d.path = ?
            """,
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
            SELECT c.chunk_index, c.text, c.char_count
            FROM chunks c
            JOIN documents d ON d.id = c.document_id
            WHERE d.path = ?
            ORDER BY c.chunk_index
            LIMIT ?
            """,
            (row["path"], preview_limit),
        ).fetchall()
        all_chunk_rows = conn.execute(
            """
            SELECT c.chunk_index, c.text, c.char_count
            FROM chunks c
            JOIN documents d ON d.id = c.document_id
            WHERE d.path = ?
            ORDER BY c.chunk_index
            """,
            (row["path"],),
        ).fetchall()
        previews: list[ChunkPreview] = []
        for preview_row in preview_rows:
            chunk_index = preview_row["chunk_index"]
            start_char = 0 if chunk_index == 0 else chunk_index * (config.chunk_size_chars - config.chunk_overlap_chars)
            end_char = start_char + preview_row["char_count"] - 1 if preview_row["char_count"] else start_char
            preview_text, preview_truncated = _build_preview(preview_row["text"])
            previews.append(
                ChunkPreview(
                    chunk_index=chunk_index,
                    start_char=start_char,
                    end_char=end_char,
                    char_count=preview_row["char_count"],
                    preview=preview_text,
                    preview_truncated=preview_truncated,
                )
            )
        format_name, render_mode = get_format_details(Path(row["filename"]))
        reconstructed_text = _reconstruct_document_text(all_chunk_rows, config.chunk_overlap_chars)
        chat_diagnostics = analyze_chat_shape(reconstructed_text, format_name)
        extraction_label = None
        extraction_detail = None
        weak_extraction = False
        extraction_engine = None
        path_label = None
        path_detail = None
        route_label = None
        route_detail = None
        if format_name == "pdf":
            pdf_details = extract_pdf_details(Path(row["path"]))
            extraction_label = pdf_details.diagnostic_label
            extraction_detail = pdf_details.diagnostic_detail
            weak_extraction = pdf_details.weak_extraction
            extraction_engine = pdf_details.engine
            path_label = pdf_details.path_label
            path_detail = pdf_details.path_detail
            render_mode = pdf_details.render_mode
            route_label = pdf_details.route_label
            route_detail = pdf_details.route_detail
        inspections.append(
            DocumentInspection(
                path=row["path"],
                filename=row["filename"],
                format_name=format_name,
                render_mode=render_mode,
                status=row["status"],
                status_detail=row["error_message"] or "none",
                file_hash=row["file_hash"],
                file_size_bytes=row["file_size"] or 0,
                indexed_time=row["indexed_time"],
                rendered_chars=rendered_chars,
                chunk_count=chunk_count,
                chunk_size=config.chunk_size_chars,
                chunk_overlap=config.chunk_overlap_chars,
                large_content=is_large_rendered_content(rendered_chars, config.chunk_size_chars),
                preview_limit=preview_limit,
                preview_char_limit=PREVIEW_CHAR_LIMIT,
                previews_truncated=chunk_count > preview_limit,
                searchable=searchable,
                chat_shape=chat_diagnostics.chat_shape,
                conversation_blocks=chat_diagnostics.conversation_blocks,
                timestamp_role_lines=chat_diagnostics.timestamp_role_lines,
                extraction_label=extraction_label,
                extraction_detail=extraction_detail,
                weak_extraction=weak_extraction,
                extraction_engine=extraction_engine,
                path_label=path_label,
                path_detail=path_detail,
                route_label=route_label,
                route_detail=route_detail,
                chunk_previews=previews,
            )
        )

    return inspections
