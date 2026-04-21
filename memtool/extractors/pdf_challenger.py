from __future__ import annotations

from dataclasses import dataclass
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys


@dataclass(slots=True)
class StructuredPdfChallengeResult:
    text: str
    rendered_chars: int
    engine: str
    render_mode: str
    status: str
    diagnostic_label: str
    diagnostic_detail: str


REPO_ROOT = Path(__file__).resolve().parents[2]
HELPER_PYTHON = REPO_ROOT / ".venv-pdf" / "Scripts" / "python.exe"
WINDOWS_POPPLER_DIR = Path(
    r"C:\Users\alanh\AppData\Local\Microsoft\WinGet\Packages\oschwartz10612.Poppler_Microsoft.Winget.Source_8wekyb3d8bbwe\poppler-25.07.0\Library\bin"
)
WINDOWS_TESSERACT_DIR = Path(r"C:\Program Files\Tesseract-OCR")
WINDOWS_TESSERACT_EXE = WINDOWS_TESSERACT_DIR / "tesseract.exe"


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


def _helper_available() -> bool:
    return HELPER_PYTHON.exists() and HELPER_PYTHON != Path(sys.executable)


def _helper_env() -> dict[str, str]:
    env = os.environ.copy()
    extra_dirs: list[str] = []
    if WINDOWS_TESSERACT_DIR.exists():
        extra_dirs.append(str(WINDOWS_TESSERACT_DIR))
        env.setdefault("TESSERACT_PATH", str(WINDOWS_TESSERACT_EXE))
    if WINDOWS_POPPLER_DIR.exists():
        extra_dirs.append(str(WINDOWS_POPPLER_DIR))
    if extra_dirs:
        env["PATH"] = os.pathsep.join(extra_dirs + [env.get("PATH", "")])
    return env


def _run_helper(mode: str, path: Path) -> StructuredPdfChallengeResult | None:
    if not _helper_available():
        return None

    helper_code = """
from pathlib import Path
import json
import sys

mode = sys.argv[1]
path = Path(sys.argv[2])

def normalize(text: str) -> str:
    cleaned_lines = []
    previous_blank = False
    for raw_line in text.replace("\\r\\n", "\\n").replace("\\r", "\\n").split("\\n"):
        normalized_line = raw_line.rstrip()
        if not normalized_line:
            if not previous_blank and cleaned_lines:
                cleaned_lines.append("")
            previous_blank = True
            continue
        cleaned_lines.append(normalized_line)
        previous_blank = False
    return "\\n".join(cleaned_lines).strip()

if mode == "marker":
    from marker.converters.pdf import PdfConverter
    from marker.models import create_model_dict
    from marker.output import text_from_rendered

    converter = PdfConverter(create_model_dict())
    rendered = converter(str(path))
    raw_text, _, _ = text_from_rendered(rendered)
    normalized = normalize(raw_text or "")
    print(json.dumps({
        "text": normalized,
        "rendered_chars": len(normalized),
        "engine": "marker",
        "render_mode": "heavy structured markdown",
        "status": "available",
        "diagnostic_label": "heavy fallback produced text" if normalized else "heavy fallback produced little/no text",
        "diagnostic_detail": f"marker returned {len(normalized)} char(s) of structured text" if normalized else "marker returned no useful structured text for this PDF",
    }))
elif mode == "unstructured":
    from unstructured.partition.pdf import partition_pdf

    best_joined = ""
    best_mode = "fast"
    for strategy in ("fast", "auto", "hi_res"):
        try:
            elements = partition_pdf(filename=str(path), strategy=strategy)
        except Exception:
            continue
        raw_parts = []
        for element in elements:
            text = getattr(element, "text", "") or ""
            if text.strip():
                raw_parts.append(text.strip())
        joined = normalize("\\n\\n".join(raw_parts))
        if len(joined) > len(best_joined):
            best_joined = joined
            best_mode = strategy
    print(json.dumps({
        "text": best_joined,
        "rendered_chars": len(best_joined),
        "engine": "unstructured",
        "render_mode": f"partitioned elements text ({best_mode})",
        "status": "available",
        "diagnostic_label": "deep fallback produced text" if best_joined else "deep fallback produced little/no text",
        "diagnostic_detail": f"unstructured returned {len(best_joined)} char(s) of text" if best_joined else "unstructured returned no useful text for this PDF",
    }))
else:
    raise SystemExit(f"unsupported helper mode: {mode}")
"""
    try:
        completed = subprocess.run(
            [str(HELPER_PYTHON), "-", mode, str(path)],
            input=helper_code,
            text=True,
            capture_output=True,
            check=True,
            env=_helper_env(),
        )
    except Exception:
        return None

    stdout = completed.stdout.strip()
    if not stdout:
        return None
    lines = [line for line in stdout.splitlines() if line.strip()]
    payload = json.loads(lines[-1])
    return StructuredPdfChallengeResult(**payload)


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


def probe_marker(path: Path) -> StructuredPdfChallengeResult:
    try:
        converter_module = importlib.import_module("marker.converters.pdf")
        models_module = importlib.import_module("marker.models")
        output_module = importlib.import_module("marker.output")
    except ImportError:
        helper = _run_helper("marker", path)
        if helper is not None:
            return helper
        return StructuredPdfChallengeResult(
            text="",
            rendered_chars=0,
            engine="marker",
            render_mode="heavy structured markdown",
            status="unavailable",
            diagnostic_label="heavy fallback unavailable",
            diagnostic_detail="install a working marker stack to enable the heavy PDF fallback lane",
        )

    try:
        converter = converter_module.PdfConverter(models_module.create_model_dict())
        rendered = converter(str(path))
        raw_text, _, _ = output_module.text_from_rendered(rendered)
    except Exception as exc:
        detail = str(exc).strip() or exc.__class__.__name__
        helper = _run_helper("marker", path)
        if helper is not None:
            return helper
        return StructuredPdfChallengeResult(
            text="",
            rendered_chars=0,
            engine="marker",
            render_mode="heavy structured markdown",
            status="failed",
            diagnostic_label="heavy fallback failed",
            diagnostic_detail=detail,
        )

    normalized = _normalize_structured_text(raw_text or "")
    if not normalized:
        return StructuredPdfChallengeResult(
            text="",
            rendered_chars=0,
            engine="marker",
            render_mode="heavy structured markdown",
            status="available",
            diagnostic_label="heavy fallback produced little/no text",
            diagnostic_detail="marker returned no useful structured text for this PDF",
        )

    return StructuredPdfChallengeResult(
        text=normalized,
        rendered_chars=len(normalized),
        engine="marker",
        render_mode="heavy structured markdown",
        status="available",
        diagnostic_label="heavy fallback produced text",
        diagnostic_detail=f"marker returned {len(normalized)} char(s) of structured text",
    )


def probe_unstructured(path: Path) -> StructuredPdfChallengeResult:
    try:
        module = importlib.import_module("unstructured.partition.pdf")
    except ImportError:
        helper = _run_helper("unstructured", path)
        if helper is not None:
            return helper
        return StructuredPdfChallengeResult(
            text="",
            rendered_chars=0,
            engine="unstructured",
            render_mode="partitioned elements text",
            status="unavailable",
            diagnostic_label="deep fallback unavailable",
            diagnostic_detail="install a working unstructured pdf stack to enable the Path D fallback lane",
        )

    try:
        elements = module.partition_pdf(filename=str(path), strategy="fast")
        raw_parts = []
        for element in elements:
            text = getattr(element, "text", "") or ""
            if not text.strip():
                continue
            raw_parts.append(text.strip())
        raw_text = "\n\n".join(raw_parts)
    except Exception as exc:
        detail = str(exc).strip() or exc.__class__.__name__
        helper = _run_helper("unstructured", path)
        if helper is not None:
            return helper
        return StructuredPdfChallengeResult(
            text="",
            rendered_chars=0,
            engine="unstructured",
            render_mode="partitioned elements text",
            status="failed",
            diagnostic_label="deep fallback failed",
            diagnostic_detail=detail,
        )

    normalized = _normalize_structured_text(raw_text)
    if not normalized:
        helper = _run_helper("unstructured", path)
        if helper is not None and helper.rendered_chars > 0:
            return helper
        return StructuredPdfChallengeResult(
            text="",
            rendered_chars=0,
            engine="unstructured",
            render_mode="partitioned elements text",
            status="available",
            diagnostic_label="deep fallback produced little/no text",
            diagnostic_detail="unstructured returned no useful text for this PDF",
        )

    return StructuredPdfChallengeResult(
        text=normalized,
        rendered_chars=len(normalized),
        engine="unstructured",
        render_mode="partitioned elements text",
        status="available",
        diagnostic_label="deep fallback produced text",
        diagnostic_detail=f"unstructured returned {len(normalized)} char(s) of text",
    )
