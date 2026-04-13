from __future__ import annotations

from pathlib import Path
import os
import re
import sqlite3

from memtool.config import AppConfig
from memtool.chunker import is_large_rendered_content
from memtool.extractors import get_format_details
from memtool.models import ChunkPreview, DocumentInspection
from memtool.paths import normalize_document_path


PREVIEW_CHAR_LIMIT = 80
CHAT_MESSAGE_PATTERN = re.compile(
    r"^message\s+\d+:\s*\|\s*timestamp=.*\|\s*role=.*\|\s*content=.*$",
    re.IGNORECASE,
)
TIMESTAMP_ROLE_LINE_PATTERN = re.compile(
    r"^\[\d{4}-\d{2}-\d{2}[^\]]*\]\s*[^:]{1,40}:\s*$",
    re.IGNORECASE,
)
CONVERSATION_BLOCK_PATTERN = re.compile(
    r"^(?:#\s*)?(?:chat(?:\s+export)?|conversation|thread)(?:\s*[:#-].*)?$",
    re.IGNORECASE,
)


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


def _analyze_chat_shape(text: str, format_name: str) -> tuple[str | None, int | None, bool]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return None, None, False

    timestamp_role_lines = any(
        TIMESTAMP_ROLE_LINE_PATTERN.match(line) or CHAT_MESSAGE_PATTERN.match(line)
        for line in lines
    )
    conversation_blocks = sum(
        1 for line in lines if CONVERSATION_BLOCK_PATTERN.match(line)
    )

    if conversation_blocks >= 2:
        return "multiple conversation blocks", conversation_blocks, timestamp_role_lines

    if conversation_blocks == 1 and (
        timestamp_role_lines or format_name in {"json", "csv", "markdown", "text"}
    ):
        return "one conversation", 1, timestamp_role_lines

    if timestamp_role_lines:
        return "one conversation", 1, True

    return None, None, False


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
        chat_shape, conversation_blocks, timestamp_role_lines = _analyze_chat_shape(
            reconstructed_text,
            format_name,
        )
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
                chat_shape=chat_shape,
                conversation_blocks=conversation_blocks,
                timestamp_role_lines=timestamp_role_lines,
                chunk_previews=previews,
            )
        )

    return inspections
