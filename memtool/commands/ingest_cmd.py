from __future__ import annotations

from datetime import UTC, datetime
import os
from pathlib import Path
from typing import Annotated

import typer

from memtool.command_utils import ensure_initialized_or_exit, resolve_db_path_or_exit
from memtool.config import AppConfig
from memtool.db import connect
from memtool.indexer import index_file
from memtool.paths import normalize_document_path
from memtool.scanner import scan_files


def _prune_missing_documents(
    conn,
    *,
    target: Path,
    supported_extensions: tuple[str, ...],
) -> int:
    normalized_target = normalize_document_path(target)
    removed = 0

    rows = conn.execute("SELECT id, path FROM documents").fetchall()
    for row in rows:
        document_path = row["path"]
        if Path(document_path).suffix.lower() not in supported_extensions:
            continue
        try:
            if os.path.commonpath([normalized_target, document_path]) != normalized_target:
                continue
        except ValueError:
            continue
        if Path(document_path).exists():
            continue
        conn.execute("DELETE FROM documents WHERE id = ?", (row["id"],))
        removed += 1

    if removed:
        conn.commit()
    return removed


def ingest_command(
    path: Annotated[str, typer.Argument(help="Directory containing supported files to ingest.")]
) -> None:
    target = Path(path)
    if not target.exists():
        raise typer.BadParameter(f"Path does not exist: {target}")
    if not target.is_dir():
        raise typer.BadParameter(f"Path must be a directory: {target}")

    config = AppConfig()
    conn = connect(resolve_db_path_or_exit())
    ensure_initialized_or_exit(conn)

    started = datetime.now(UTC).isoformat()
    run_cursor = conn.execute(
        "INSERT INTO ingest_runs (started_time) VALUES (?)",
        (started,),
    )
    run_id = run_cursor.lastrowid

    files = scan_files(target, config.supported_extensions)
    _prune_missing_documents(
        conn,
        target=target.resolve(strict=True),
        supported_extensions=config.supported_extensions,
    )

    indexed = 0
    updated = 0
    skipped = 0
    failed = 0
    total_chunks = 0
    total_rendered_chars = 0
    large_files = 0
    chat_like_files = 0
    one_conversation_files = 0
    multi_block_files = 0
    generic_files = 0
    format_counts: dict[str, int] = {}

    for file_path in files:
        try:
            result = index_file(
                conn=conn,
                path=file_path,
                chunk_size=config.chunk_size_chars,
                overlap=config.chunk_overlap_chars,
                max_file_size_bytes=config.max_file_size_bytes,
                max_rendered_chars=config.max_rendered_chars,
            )
            total_chunks += result.chunk_count
            total_rendered_chars += result.rendered_chars
            format_counts[result.format_name] = format_counts.get(result.format_name, 0) + 1
            limit_note = f", limit={result.limit_reason}" if result.limit_applied else ""
            warning_note = ", warning=large rendered content" if result.large_content else ""
            extract_note = (
                f", pdf={result.extraction_label}"
                if result.extraction_label is not None
                else ""
            )
            path_note = (
                f", path={result.path_label}"
                if result.path_label is not None
                else ""
            )
            route_note = (
                f", route={result.route_label}"
                if result.route_label is not None
                else ""
            )
            if result.chat_shape is None:
                chat_note = ", shape=generic"
                generic_files += 1
            elif result.chat_shape == "one conversation":
                chat_note = ", shape=chat-like/one conversation"
                chat_like_files += 1
                one_conversation_files += 1
            else:
                chat_note = (
                    f", shape=chat-like/multiple blocks ({result.conversation_blocks})"
                )
                chat_like_files += 1
                multi_block_files += 1
            line_detail = (
                ", lines=timestamp/role"
                if result.timestamp_role_lines
                else ", lines=no timestamp/role"
            )
            if result.action == "indexed":
                indexed += 1
                if result.large_content:
                    large_files += 1
                typer.echo(
                    f"INDEXED  {file_path} "
                    f"(format={result.format_name}, chunks={result.chunk_count}, chars={result.rendered_chars}, "
                    f"chunking={result.chunk_size}/{result.chunk_overlap}"
                    f"{warning_note}{chat_note}{line_detail}{extract_note}{path_note}{route_note}{limit_note})"
                )
            elif result.action == "updated":
                updated += 1
                if result.large_content:
                    large_files += 1
                typer.echo(
                    f"UPDATED  {file_path} "
                    f"(format={result.format_name}, chunks={result.chunk_count}, chars={result.rendered_chars}, "
                    f"chunking={result.chunk_size}/{result.chunk_overlap}"
                    f"{warning_note}{chat_note}{line_detail}{extract_note}{path_note}{route_note}{limit_note})"
                )
            elif result.action == "rejected":
                skipped += 1
                typer.echo(
                    f"REJECTED {file_path} "
                    f"(format={result.format_name}, size={result.file_size_bytes} bytes, limit={result.limit_reason})"
                )
            else:
                skipped += 1
                if result.large_content:
                    large_files += 1
                typer.echo(
                    f"SKIPPED  {file_path} "
                    f"(unchanged hash, format={result.format_name}, chunks={result.chunk_count}, chars={result.rendered_chars}, "
                    f"chunking={result.chunk_size}/{result.chunk_overlap}"
                    f"{warning_note}{chat_note}{line_detail}{extract_note}{path_note}{route_note}{limit_note})"
                )
        except Exception as exc:
            failed += 1
            conn.execute(
                """
                INSERT INTO errors (path, stage, message, created_time)
                VALUES (?, ?, ?, ?)
                """,
                (
                    str(file_path),
                    "ingest",
                    str(exc),
                    datetime.now(UTC).isoformat(),
                ),
            )
            conn.commit()
            typer.echo(f"FAILED   {file_path} ({exc})")

    conn.execute(
        """
        UPDATE ingest_runs
        SET finished_time = ?,
            files_seen = ?,
            files_indexed = ?,
            files_updated = ?,
            files_skipped = ?,
            files_failed = ?
        WHERE id = ?
        """,
        (
            datetime.now(UTC).isoformat(),
            len(files),
            indexed,
            updated,
            skipped,
            failed,
            run_id,
        ),
    )
    conn.commit()
    conn.close()

    typer.echo("")
    typer.echo(f"Files seen: {len(files)}")
    typer.echo(f"Indexed:    {indexed}")
    typer.echo(f"Updated:    {updated}")
    typer.echo(f"Skipped:    {skipped}")
    typer.echo(f"Failed:     {failed}")
    typer.echo(f"Chunks:     {total_chunks}")
    typer.echo(f"Rendered:   {total_rendered_chars} char(s)")
    typer.echo(f"Chunking:   size={config.chunk_size_chars} overlap={config.chunk_overlap_chars}")
    typer.echo(f"Limits:     file_size<={config.max_file_size_bytes} bytes rendered<={config.max_rendered_chars} chars")
    typer.echo(f"Warnings:   {large_files} large file(s)")
    typer.echo(f"Chat:       {chat_like_files} chat-like file(s)")
    typer.echo(f"Convos:     {one_conversation_files} one conversation, {multi_block_files} multi-block, {generic_files} generic")
    if len(files) >= 5:
        format_summary = " ".join(
            f"{name}={count}" for name, count in sorted(format_counts.items())
        )
        avg_chunks = total_chunks / len(files) if files else 0
        avg_chars = total_rendered_chars / len(files) if files else 0
        typer.echo("Archive:    large mixed archive summary enabled")
        typer.echo(f"Formats:    {format_summary}")
        typer.echo(f"Averages:   chunks={avg_chunks:.1f}/file rendered={avg_chars:.1f} char(s)/file")
    typer.echo("")
    typer.echo(
        f"Summary: {len(files)} file(s), {indexed} indexed, {updated} updated, {skipped} skipped, {failed} failed."
    )
