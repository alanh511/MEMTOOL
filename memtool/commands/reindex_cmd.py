from __future__ import annotations

from pathlib import Path

import typer

from memtool.command_utils import ensure_initialized_or_exit, resolve_db_path_or_exit
from memtool.config import AppConfig
from memtool.db import connect
from memtool.reindex import reindex_path


def reindex_command(path: str) -> None:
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

    typer.echo("memtool reindex")
    typer.echo("")
    for file_path, result in results:
        if result == "indexed":
            indexed += 1
            typer.echo(f"Indexed:    {file_path}")
        elif result == "reindexed":
            reindexed += 1
            typer.echo(f"Reindexed:  {file_path}")
        else:
            updated += 1
            typer.echo(f"Updated:    {file_path}")

    typer.echo("")
    typer.echo(f"Files seen: {len(results)}")
    typer.echo(f"Indexed:    {indexed}")
    typer.echo(f"Reindexed:  {reindexed}")
    typer.echo(f"Updated:    {updated}")
    typer.echo("")
    typer.echo(
        f"Summary: {len(results)} file(s), {reindexed} reindexed, {indexed} indexed, {updated} updated."
    )
