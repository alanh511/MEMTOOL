from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from memtool.extractors.pdf_challenger import probe_pymupdf4llm
from memtool.extractors.pdf_extractor import extract_pdf_path_a_details


def _build_preview(text: str, limit: int = 120) -> str:
    collapsed = " ".join(text.split())
    if len(collapsed) <= limit:
        return collapsed
    return collapsed[: limit - 3] + "..."


def _build_recommendation(
    ordinary_chars: int,
    ordinary_weak: bool,
    challenger_status: str,
    challenger_chars: int,
) -> str:
    if challenger_status != "available":
        return "challenger unavailable or failed; ordinary path remains the only usable local result here"
    if not ordinary_weak and challenger_chars <= ordinary_chars + 40:
        return "ordinary path appears sufficient for this PDF; challenger is not materially better here"
    if ordinary_weak and challenger_chars > ordinary_chars:
        return "challenger looks worth deeper review; it may preserve structure better than the ordinary path"
    if ordinary_weak:
        return "ordinary path is weak and challenger does not clearly improve this PDF yet"
    if challenger_chars > ordinary_chars + 40:
        return "challenger shows materially richer structured output; review it before changing any default behavior"
    return "ordinary path remains the safer default; challenger is available for deeper review"


def pdf_compare_command(
    path: Annotated[str, typer.Argument(help="PDF file to compare with the structured challenger.")]
) -> None:
    target = Path(path)
    if not target.exists():
        raise typer.BadParameter(f"Path does not exist: {target}")
    if not target.is_file():
        raise typer.BadParameter(f"Path must be a file: {target}")
    if target.suffix.lower() != ".pdf":
        raise typer.BadParameter(f"Path must be a PDF file: {target}")

    ordinary = extract_pdf_path_a_details(target)
    challenger = probe_pymupdf4llm(target)
    recommendation = _build_recommendation(
        ordinary_chars=ordinary.rendered_chars,
        ordinary_weak=ordinary.weak_extraction,
        challenger_status=challenger.status,
        challenger_chars=challenger.rendered_chars,
    )

    typer.echo("memtool pdf-compare")
    typer.echo(f"File:             {target}")
    typer.echo("")
    typer.echo("Ordinary Result")
    typer.echo("Path:             pypdf ordinary text PDF pages")
    typer.echo(f"Outcome:          {ordinary.diagnostic_label}")
    typer.echo(f"Detail:           {ordinary.diagnostic_detail}")
    typer.echo(f"Rendered Chars:   {ordinary.rendered_chars}")
    typer.echo(
        f"Preview:          {_build_preview(ordinary.text) if ordinary.text else 'none'}"
    )
    typer.echo("")
    typer.echo("Structured Challenger")
    typer.echo("Path:             pymupdf4llm structured markdown")
    typer.echo(f"Status:           {challenger.status}")
    typer.echo(f"Outcome:          {challenger.diagnostic_label}")
    typer.echo(f"Detail:           {challenger.diagnostic_detail}")
    typer.echo(f"Rendered Chars:   {challenger.rendered_chars}")
    typer.echo(
        f"Preview:          {_build_preview(challenger.text) if challenger.text else 'none'}"
    )
    typer.echo("")
    typer.echo("Comparison Summary")
    typer.echo(
        "Ordinary Trust:   "
        + ("weak ordinary result" if ordinary.weak_extraction else "usable ordinary result")
    )
    typer.echo(
        "Challenger View:  "
        + (
            "available for review"
            if challenger.status == "available"
            else "not available for review"
        )
    )
    typer.echo(f"Recommendation:   {recommendation}")
    typer.echo("")
    typer.echo("Summary: ordinary path preserved; structured challenger compared without changing default ingest.")
