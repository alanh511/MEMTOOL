from __future__ import annotations

import typer

from memtool.command_utils import ensure_initialized_or_exit, resolve_db_path_or_exit
from memtool.db import connect
from memtool.search_exact import search_exact


def search_command(query: str) -> None:
    conn = connect(resolve_db_path_or_exit())
    ensure_initialized_or_exit(conn)

    try:
        hits = search_exact(conn, query)
    except ValueError as exc:
        conn.close()
        typer.echo(str(exc))
        raise typer.Exit(code=1) from exc

    conn.close()

    if not hits:
        typer.echo("memtool search")
        typer.echo("Results: 0 hits.")
        raise typer.Exit(code=0)

    typer.echo("memtool search")
    typer.echo("")
    for hit in hits:
        typer.echo(f"Path:    {hit.path}")
        typer.echo(f"Chunk:   {hit.chunk_index}")
        typer.echo(f"Snippet: {hit.snippet}")
        typer.echo("")
    typer.echo(f"Summary: {len(hits)} hit(s).")
