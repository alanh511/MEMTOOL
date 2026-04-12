from __future__ import annotations

import typer

from memtool.command_utils import ensure_initialized_or_exit, resolve_db_path_or_exit
from memtool.db import connect
from memtool.reset import hard_reset


def reset_command(yes: bool = typer.Option(False, "--yes", help="Confirm reset")) -> None:
    if not yes:
        typer.echo("Refusing reset without --yes")
        raise typer.Exit(code=1)

    conn = connect(resolve_db_path_or_exit())
    ensure_initialized_or_exit(conn)
    hard_reset(conn)
    conn.close()
    typer.echo("Reset complete.")
