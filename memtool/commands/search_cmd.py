from __future__ import annotations

from collections import OrderedDict
from pathlib import Path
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
    typer.echo(f"Match Rules:         {plan.match_reason}")
    if not hits:
        typer.echo("Results: 0 hits.")
        typer.echo("Guidance:            Try fewer terms, a shorter phrase, or `memtool inspect` to review indexed content.")
        typer.echo("")
        typer.echo("Summary: hits=0.")
        raise typer.Exit(code=0)

    typer.echo(f"Ordering:            {plan.ordering_reason}")
    typer.echo("Grouping:            hits grouped by file")
    grouped_hits: OrderedDict[str, list] = OrderedDict()
    for hit in hits:
        grouped_hits.setdefault(hit.path, []).append(hit)

    parent_dirs = {str(Path(path).parent) for path in grouped_hits}
    directory_counts: OrderedDict[str, int] = OrderedDict()
    for path, file_hits in grouped_hits.items():
        directory = str(Path(path).parent)
        directory_counts[directory] = directory_counts.get(directory, 0) + len(file_hits)

    typer.echo("")
    if len(grouped_hits) >= 4:
        typer.echo("Archive View:        grouped file summary enabled")
        if len(directory_counts) > 1:
            dir_summary = " | ".join(
                f"{directory}={count} hit(s)" for directory, count in directory_counts.items()
            )
            typer.echo(f"Directories:         {dir_summary}")
        typer.echo("")
    current_directory: str | None = None
    for path, file_hits in grouped_hits.items():
        directory = str(Path(path).parent)
        if len(parent_dirs) > 1 and directory != current_directory:
            typer.echo(f"Directory:           {directory}")
            typer.echo("")
            current_directory = directory

        typer.echo(f"File:                {path}")
        typer.echo(f"File Hits:           {len(file_hits)}")
        for hit in file_hits:
            typer.echo(f"Chunk:               {hit.chunk_index}")
            typer.echo(f"Hit Reason:          {plan.match_reason}")
            if hit.chat_context:
                typer.echo(f"Chat Context:        {hit.chat_context}")
            typer.echo(f"Snippet:             {hit.snippet}")
            typer.echo("")
        typer.echo("")
    typer.echo(f"Files Matched:       {len(grouped_hits)}")
    typer.echo(f"Results:             {len(hits)} hit(s)")
    typer.echo(f"Summary: hits={len(hits)}, files={len(grouped_hits)}, mode={plan.mode_label}.")
