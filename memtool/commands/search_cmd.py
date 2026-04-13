from __future__ import annotations

from typing import Annotated

import typer

from memtool.command_utils import ensure_initialized_or_exit, resolve_db_path_or_exit
from memtool.db import connect
from memtool.search_exact import search_exact


def search_command(
    query: Annotated[str, typer.Argument(help="Search query to run against indexed chunks.")]
) -> None:
    conn = connect(resolve_db_path_or_exit())
    ensure_initialized_or_exit(conn)

    try:
        plan, hits = search_exact(conn, query)
    except ValueError as exc:
        conn.close()
        typer.echo(str(exc))
        raise typer.Exit(code=1) from exc

    conn.close()

    typer.echo("memtool search")
    typer.echo(f"Query:               {query}")
    typer.echo(f"Search Mode:         {plan.mode_label}")
    typer.echo(f"Match Reason:        {plan.match_reason}")
    if not hits:
        typer.echo("Results: 0 hits.")
        typer.echo("Guidance:            Try fewer terms, a shorter phrase, or `memtool inspect` to review indexed content.")
        typer.echo("")
        typer.echo("Summary: hits=0.")
        raise typer.Exit(code=0)

    typer.echo("")
    for hit in hits:
        typer.echo(f"Path:                {hit.path}")
        typer.echo(f"Chunk:               {hit.chunk_index}")
        typer.echo(f"Matched By:          {plan.match_reason}")
        if hit.chat_context:
            typer.echo(f"Chat Context:        {hit.chat_context}")
        typer.echo(f"Snippet:             {hit.snippet}")
        typer.echo("")
    typer.echo(f"Results:             {len(hits)} hit(s)")
    typer.echo(f"Summary: hits={len(hits)}, mode={plan.mode_label}.")
