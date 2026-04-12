from __future__ import annotations

import typer

from memtool.command_utils import ensure_initialized_or_exit, resolve_db_path_or_exit
from memtool.db import connect
from memtool.repair import repair_index_state


def repair_command() -> None:
    conn = connect(resolve_db_path_or_exit())
    ensure_initialized_or_exit(conn)

    try:
        report = repair_index_state(conn)
    finally:
        conn.close()

    typer.echo("memtool repair")
    typer.echo(f"Before Integrity:    {'healthy' if report.before_healthy else 'mismatch detected'}")
    typer.echo(
        f"Restored Triggers:   {', '.join(report.restored_triggers) if report.restored_triggers else 'none'}"
    )
    typer.echo(f"Rebuilt FTS:         {'yes' if report.rebuilt_fts else 'no'}")
    typer.echo(
        f"Before Mismatches:   documents={report.before_missing_document_rows}, "
        f"missing_fts={report.before_missing_fts_rows}, orphaned_fts={report.before_orphaned_fts_rows}"
    )
    typer.echo(
        f"After Mismatches:    documents={report.after_missing_document_rows}, "
        f"missing_fts={report.after_missing_fts_rows}, orphaned_fts={report.after_orphaned_fts_rows}"
    )
    typer.echo(f"FTS Rows:            before={report.before_fts_rows}, after={report.after_fts_rows}")
    typer.echo(f"After Integrity:     {'healthy' if report.after_healthy else 'mismatch detected'}")
    typer.echo("")
    typer.echo("Guidance:")
    for line in report.remaining_guidance:
        typer.echo(f"- {line}")
    typer.echo("")
    typer.echo(f"Results:             {'healthy' if report.after_healthy else 'mismatch detected'}")
    typer.echo(
        f"Summary: repair={'complete' if report.after_healthy else 'partial'}, "
        f"triggers_restored={len(report.restored_triggers)}, rebuilt_fts={'yes' if report.rebuilt_fts else 'no'}."
    )

    if not report.after_healthy:
        raise typer.Exit(code=1)
