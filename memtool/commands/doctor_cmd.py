from __future__ import annotations

import typer

from memtool.doctor import get_doctor_report


def doctor_command() -> None:
    report = get_doctor_report()
    trigger_status = report["fts_triggers"]
    counts = report["counts"]

    typer.echo("memtool doctor")
    typer.echo(f"App Dir:      {report['app_dir']}")
    typer.echo(f"DB Path:      {report['db_path']}")
    typer.echo(f"Log Path:     {report['log_path']}")
    typer.echo(f"Initialized:  {'yes' if report['initialized'] else 'no'}")
    for trigger_name, exists in trigger_status.items():
        typer.echo(f"Trigger {trigger_name}: {'yes' if exists else 'no'}")
    typer.echo(f"Documents:    {counts['documents']}")
    typer.echo(f"Chunks:       {counts['chunks']}")
    typer.echo(f"Errors:       {counts['errors']}")
    typer.echo("")
    typer.echo(
        f"Summary: initialized={ 'yes' if report['initialized'] else 'no' }, documents={counts['documents']}, chunks={counts['chunks']}, errors={counts['errors']}."
    )
