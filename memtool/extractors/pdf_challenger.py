from __future__ import annotations

from dataclasses import dataclass
import importlib
from pathlib import Path


@dataclass(slots=True)
class StructuredPdfChallengeResult:
    text: str
    rendered_chars: int
    engine: str
    render_mode: str
    status: str
    diagnostic_label: str
    diagnostic_detail: str


def _normalize_structured_text(text: str) -> str:
    cleaned_lines: list[str] = []
    previous_blank = False
    for raw_line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        normalized_line = raw_line.rstrip()
        if not normalized_line:
            if not previous_blank and cleaned_lines:
                cleaned_lines.append("")
            previous_blank = True
            continue
        cleaned_lines.append(normalized_line)
        previous_blank = False
    return "\n".join(cleaned_lines).strip()


def probe_pymupdf4llm(path: Path) -> StructuredPdfChallengeResult:
    try:
        module = importlib.import_module("pymupdf4llm")
    except ImportError:
        return StructuredPdfChallengeResult(
            text="",
            rendered_chars=0,
            engine="pymupdf4llm",
            render_mode="structured markdown",
            status="unavailable",
            diagnostic_label="structured challenger unavailable",
            diagnostic_detail="install pymupdf4llm to compare the structured PDF challenger",
        )

    try:
        raw_text = module.to_markdown(str(path)) or ""
    except Exception as exc:
        return StructuredPdfChallengeResult(
            text="",
            rendered_chars=0,
            engine="pymupdf4llm",
            render_mode="structured markdown",
            status="failed",
            diagnostic_label="structured challenger failed",
            diagnostic_detail=str(exc),
        )

    normalized = _normalize_structured_text(raw_text)
    if not normalized:
        return StructuredPdfChallengeResult(
            text="",
            rendered_chars=0,
            engine="pymupdf4llm",
            render_mode="structured markdown",
            status="available",
            diagnostic_label="structured challenger produced little/no text",
            diagnostic_detail="pymupdf4llm returned no useful structured text for this PDF",
        )

    return StructuredPdfChallengeResult(
        text=normalized,
        rendered_chars=len(normalized),
        engine="pymupdf4llm",
        render_mode="structured markdown",
        status="available",
        diagnostic_label="structured challenger produced text",
        diagnostic_detail=f"pymupdf4llm returned {len(normalized)} char(s) of structured text",
    )
