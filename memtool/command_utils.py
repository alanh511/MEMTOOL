from __future__ import annotations

from pathlib import Path
import sqlite3

import typer

from memtool.db import MemtoolNotInitializedError, require_initialized
from memtool.paths import PathConfigError, get_db_path


def resolve_db_path_or_exit() -> Path:
    try:
        return get_db_path()
    except PathConfigError as exc:
        typer.echo(str(exc))
        raise typer.Exit(code=1) from exc


def ensure_initialized_or_exit(conn: sqlite3.Connection) -> None:
    try:
        require_initialized(conn)
    except MemtoolNotInitializedError as exc:
        conn.close()
        typer.echo(str(exc))
        raise typer.Exit(code=1) from exc
