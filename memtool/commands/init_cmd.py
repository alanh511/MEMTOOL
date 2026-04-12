from __future__ import annotations

import importlib.resources as resources

import typer

from memtool.command_utils import resolve_db_path_or_exit
from memtool.db import connect, init_schema
from memtool.paths import get_app_dir, get_logs_dir


def init_command() -> None:
    app_dir = get_app_dir()
    logs_dir = get_logs_dir()
    db_path = resolve_db_path_or_exit()

    app_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)

    schema_sql = resources.files("memtool").joinpath("schema.sql").read_text(encoding="utf-8")

    conn = connect(db_path)
    init_schema(conn, schema_sql)
    conn.close()

    typer.echo(f"Initialized memtool at: {app_dir}")
    typer.echo(f"Database: {db_path}")
