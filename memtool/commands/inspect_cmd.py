from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from memtool.command_utils import ensure_initialized_or_exit, resolve_db_path_or_exit
from memtool.db import connect
from memtool.inspect import inspect_documents


def inspect_command(
    path: Annotated[str, typer.Argument(help="Indexed file or directory to inspect.")]
) -> None:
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
        typer.echo("")
        typer.echo("Summary: documents=0.")
        raise typer.Exit(code=0)

    typer.echo("memtool inspect")
    typer.echo(f"Results:             {len(inspections)} document(s)")
    typer.echo("")
    for inspection in inspections:
        typer.echo(f"File:         {inspection.filename}")
        typer.echo(f"Format:       {inspection.format_name}")
        typer.echo(f"Render Mode:  {inspection.render_mode}")
        typer.echo(f"Path:         {inspection.path}")
        typer.echo(f"Status:       {inspection.status}")
        typer.echo(f"Status Note:  {inspection.status_detail}")
        if inspection.extraction_label:
            typer.echo(f"PDF Outcome:  {inspection.extraction_label}")
            typer.echo(f"PDF Detail:   {inspection.extraction_detail}")
        if inspection.path_label:
            typer.echo(f"PDF Path:     {inspection.path_label}")
            typer.echo(f"Path Detail:  {inspection.path_detail}")
        if inspection.route_label:
            typer.echo(f"PDF Route:    {inspection.route_label}")
            typer.echo(f"Route Detail: {inspection.route_detail}")
        if inspection.extraction_engine:
            typer.echo(f"PDF Engine:   {inspection.extraction_engine}")
        typer.echo(f"File Hash:    {inspection.file_hash}")
        typer.echo(f"File Size:    {inspection.file_size_bytes} bytes")
        typer.echo(f"Indexed Time: {inspection.indexed_time}")
        typer.echo(f"Rendered:     {inspection.rendered_chars} char(s)")
        typer.echo(f"Chunks:       {inspection.chunk_count}")
        typer.echo(
            f"Chunking:     size={inspection.chunk_size} overlap={inspection.chunk_overlap}"
        )
        if inspection.chat_shape is not None:
            typer.echo(f"Chat Shape:   {inspection.chat_shape}")
            typer.echo(
                f"Chat Blocks:  {inspection.conversation_blocks if inspection.conversation_blocks is not None else 'unknown'}"
            )
            typer.echo(
                f"Chat Lines:   {'timestamp/role style lines detected' if inspection.timestamp_role_lines else 'timestamp/role style lines not detected'}"
            )
        typer.echo(
            f"Preview:      first {inspection.preview_limit} chunk(s), {inspection.preview_char_limit} char(s) each"
        )
        typer.echo(
            f"Chunk Note:   {'large rendered content spans multiple chunks' if inspection.large_content else 'rendered content fits normal chunking expectations'}"
        )
        if inspection.weak_extraction:
            typer.echo("Extract Note: extracted text is weak; the PDF may be harder than the ordinary PDF path supports")
        if inspection.previews_truncated:
            typer.echo(
                f"Preview Note: showing first {inspection.preview_limit} of {inspection.chunk_count} chunk(s)"
            )
        else:
            typer.echo("Preview Note: full chunk preview set shown")
        typer.echo(f"Searchable:   {'yes' if inspection.searchable else 'no'}")
        if inspection.chunk_previews:
            for preview in inspection.chunk_previews:
                typer.echo(
                    f"Chunk {preview.chunk_index}:     chars={preview.char_count} "
                    f"range={preview.start_char}-{preview.end_char} {preview.preview}"
                    f"{' [preview truncated]' if preview.preview_truncated else ''}"
                )
        else:
            typer.echo("Chunk Previews: none")
        typer.echo("")
    typer.echo(f"Summary: documents={len(inspections)}.")
