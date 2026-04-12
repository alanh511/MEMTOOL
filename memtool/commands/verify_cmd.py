from __future__ import annotations

import typer

from memtool.command_utils import ensure_initialized_or_exit, resolve_db_path_or_exit
from memtool.db import connect
from memtool.verify import get_verify_report


def verify_command() -> None:
    conn = connect(resolve_db_path_or_exit())
    ensure_initialized_or_exit(conn)

    try:
        report = get_verify_report(conn)
    finally:
        conn.close()

    typer.echo("memtool verify")
    typer.echo(f"Documents:           {report['documents']}")
    typer.echo(f"Chunks:              {report['chunks']}")
    typer.echo(f"FTS Rows:            {report['fts_rows']}")
    typer.echo(f"Missing Documents:   {report['missing_document_rows']}")
    typer.echo(f"Missing FTS Rows:    {report['missing_fts_rows']}")
    typer.echo(f"Orphaned FTS Rows:   {report['orphaned_fts_rows']}")
    typer.echo(
        f"Missing Triggers:    {', '.join(report['missing_triggers']) if report['missing_triggers'] else 'none'}"
    )
    typer.echo(
        f"FTS Integrity:       {'ok' if report['fts_integrity_ok'] else report['fts_integrity_message']}"
    )
    typer.echo(f"Integrity:           {'healthy' if report['healthy'] else 'mismatch detected'}")
    typer.echo("")
    typer.echo("Guidance:")
    for line in report["guidance"]:
        typer.echo(f"- {line}")
    typer.echo("")
    typer.echo(f"Results:             {'healthy' if report['healthy'] else 'mismatch detected'}")
    typer.echo(
        f"Summary: integrity={'healthy' if report['healthy'] else 'mismatch detected'}, documents={report['documents']}, chunks={report['chunks']}, fts_rows={report['fts_rows']}."
    )
    if not report["healthy"]:
        raise typer.Exit(code=1)
