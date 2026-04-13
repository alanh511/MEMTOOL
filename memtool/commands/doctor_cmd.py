from __future__ import annotations

import typer

from memtool.doctor import get_doctor_report


def doctor_command() -> None:
    report = get_doctor_report()
    trigger_status = report["fts_triggers"]
    counts = report["counts"]
    last_run = report["last_ingest_run"]

    typer.echo("memtool doctor")
    typer.echo(f"App Dir:      {report['app_dir']}")
    typer.echo(f"DB Path:      {report['db_path']}")
    typer.echo(f"Log Path:     {report['log_path']}")
    typer.echo(f"DB Exists:    {'yes' if report['db_exists'] else 'no'}")
    typer.echo(f"Log Exists:   {'yes' if report['log_exists'] else 'no'}")
    typer.echo(f"Initialized:  {'yes' if report['initialized'] else 'no'}")
    for trigger_name, exists in trigger_status.items():
        typer.echo(f"Trigger {trigger_name}: {'yes' if exists else 'no'}")
    typer.echo(f"Trigger Health: {'healthy' if report['trigger_healthy'] else 'degraded'}")
    typer.echo(f"Chunking:     size={report['chunk_size_chars']} overlap={report['chunk_overlap_chars']}")
    typer.echo(f"Chunk Warn:   rendered >= {report['large_content_threshold_chars']} char(s)")
    typer.echo(f"Limits:       file_size<={report['max_file_size_bytes']} bytes rendered<={report['max_rendered_chars']} chars")
    typer.echo(
        f"Preview:      first {report['preview_limit_chunks']} chunk(s), {report['preview_char_limit']} char(s) each"
    )
    typer.echo(f"Formats:      {', '.join(report['supported_extensions'])}")
    typer.echo(f"Archive:      {report['archive_scale']}")
    if report["format_counts"]:
        breakdown = " ".join(
            f"{name}={count}" for name, count in report["format_counts"].items()
        )
        typer.echo(f"Formats Seen: {breakdown}")
    typer.echo(f"Documents:    {counts['documents']}")
    typer.echo(f"Chunks:       {counts['chunks']}")
    typer.echo(f"Errors:       {counts['errors']}")
    if last_run:
        typer.echo(
            "Last Ingest:  "
            f"seen={last_run['files_seen']} indexed={last_run['files_indexed']} "
            f"updated={last_run['files_updated']} skipped={last_run['files_skipped']} "
            f"failed={last_run['files_failed']}"
        )
    else:
        typer.echo("Last Ingest:  none")
    typer.echo("")
    typer.echo(
        f"Summary: initialized={'yes' if report['initialized'] else 'no'}, trigger_health={'healthy' if report['trigger_healthy'] else 'degraded'}, documents={counts['documents']}, chunks={counts['chunks']}, errors={counts['errors']}."
    )
