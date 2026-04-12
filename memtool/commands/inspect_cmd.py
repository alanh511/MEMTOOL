from __future__ import annotations

from pathlib import Path

import typer

from memtool.command_utils import ensure_initialized_or_exit, resolve_db_path_or_exit
from memtool.db import connect
from memtool.inspect import inspect_documents


def inspect_command(path: str) -> None:
    target = Path(path)
    if not target.exists():
        raise typer.BadParameter(f"Path does not exist: {target}")

    conn = connect(resolve_db_path_or_exit())
    ensure_initialized_or_exit(conn)

    try:
        inspections = inspect_documents(conn, target)
    finally:
        conn.close()

    if not inspections:
        typer.echo("memtool inspect")
        typer.echo("Results: 0 documents.")
        raise typer.Exit(code=0)

    typer.echo("memtool inspect")
    typer.echo(f"Documents: {len(inspections)}")
    typer.echo("")
    for inspection in inspections:
        typer.echo(f"Path:         {inspection.path}")
        typer.echo(f"Status:       {inspection.status}")
        typer.echo(f"File Hash:    {inspection.file_hash}")
        typer.echo(f"Indexed Time: {inspection.indexed_time}")
        typer.echo(f"Chunks:       {inspection.chunk_count}")
        typer.echo(f"Searchable:   {'yes' if inspection.searchable else 'no'}")
        if inspection.chunk_previews:
            for preview in inspection.chunk_previews:
                typer.echo(f"Chunk {preview.chunk_index}:     {preview.preview}")
        else:
            typer.echo("Chunk Previews: none")
        typer.echo("")
    typer.echo(f"Summary: {len(inspections)} document(s).")
