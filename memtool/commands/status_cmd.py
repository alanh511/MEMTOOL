from __future__ import annotations

import typer

from memtool.command_utils import ensure_initialized_or_exit, resolve_db_path_or_exit
from memtool.db import connect
from memtool.status import get_status


def status_command() -> None:
    conn = connect(resolve_db_path_or_exit())
    ensure_initialized_or_exit(conn)
    status = get_status(conn)
    conn.close()

    typer.echo("memtool status")
    typer.echo(f"Documents:           {status['documents']}")
    typer.echo(f"Chunks:              {status['chunks']}")
    typer.echo(f"Errors:              {status['errors']}")
    typer.echo("")
    typer.echo(
        f"Summary: documents={status['documents']}, chunks={status['chunks']}, errors={status['errors']}."
    )
