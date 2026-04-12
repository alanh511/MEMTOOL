from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import typer

from memtool.command_utils import ensure_initialized_or_exit, resolve_db_path_or_exit
from memtool.config import AppConfig
from memtool.db import connect
from memtool.indexer import index_file
from memtool.scanner import scan_files


def ingest_command(path: str) -> None:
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

    indexed = 0
    updated = 0
    skipped = 0
    failed = 0

    for file_path in files:
        try:
            result = index_file(
                conn=conn,
                path=file_path,
                chunk_size=config.chunk_size_chars,
                overlap=config.chunk_overlap_chars,
            )
            if result == "indexed":
                indexed += 1
                typer.echo(f"INDEXED  {file_path}")
            elif result == "updated":
                updated += 1
                typer.echo(f"UPDATED  {file_path}")
            else:
                skipped += 1
                typer.echo(f"SKIPPED  {file_path} (unchanged hash)")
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
