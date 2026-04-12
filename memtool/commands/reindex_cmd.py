from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from memtool.command_utils import ensure_initialized_or_exit, resolve_db_path_or_exit
from memtool.config import AppConfig
from memtool.db import connect
from memtool.reindex import reindex_path


def reindex_command(
    path: Annotated[str, typer.Argument(help="File or directory to rebuild in the index.")]
) -> None:
    target = Path(path)
    if not target.exists():
        raise typer.BadParameter(f"Path does not exist: {target}")

    conn = connect(resolve_db_path_or_exit())
    ensure_initialized_or_exit(conn)

    try:
        results = reindex_path(conn, target, AppConfig())
    except ValueError as exc:
        conn.close()
        typer.echo(str(exc))
        raise typer.Exit(code=1) from exc

    conn.close()

    indexed = 0
    reindexed = 0
    updated = 0
    total_chunks = 0
    total_rendered_chars = 0
    large_files = 0
    config = AppConfig()

    typer.echo("memtool reindex")
    typer.echo("")
    for file_path, result in results:
        total_chunks += result.chunk_count
        total_rendered_chars += result.rendered_chars
        if result.large_content:
            large_files += 1
        if result.action == "indexed":
            indexed += 1
            typer.echo(
                f"Indexed:    {file_path} "
                f"(format={result.format_name}, chunks={result.chunk_count}, chars={result.rendered_chars}, "
                f"chunking={result.chunk_size}/{result.chunk_overlap}"
                f"{', warning=large rendered content' if result.large_content else ''})"
            )
        elif result.action == "reindexed":
            reindexed += 1
            typer.echo(
                f"Reindexed:  {file_path} "
                f"(format={result.format_name}, chunks={result.chunk_count}, chars={result.rendered_chars}, "
                f"chunking={result.chunk_size}/{result.chunk_overlap}"
                f"{', warning=large rendered content' if result.large_content else ''})"
            )
        else:
            updated += 1
            typer.echo(
                f"Updated:    {file_path} "
                f"(format={result.format_name}, chunks={result.chunk_count}, chars={result.rendered_chars}, "
                f"chunking={result.chunk_size}/{result.chunk_overlap}"
                f"{', warning=large rendered content' if result.large_content else ''})"
            )

    typer.echo("")
    typer.echo(f"Files seen: {len(results)}")
    typer.echo(f"Indexed:    {indexed}")
    typer.echo(f"Reindexed:  {reindexed}")
    typer.echo(f"Updated:    {updated}")
    typer.echo(f"Chunks:     {total_chunks}")
    typer.echo(f"Rendered:   {total_rendered_chars} char(s)")
    typer.echo(f"Chunking:   size={config.chunk_size_chars} overlap={config.chunk_overlap_chars}")
    typer.echo(f"Warnings:   {large_files} large file(s)")
    typer.echo("")
    typer.echo(
        f"Summary: {len(results)} file(s), {reindexed} reindexed, {indexed} indexed, {updated} updated."
    )
