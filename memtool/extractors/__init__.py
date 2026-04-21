from __future__ import annotations

from pathlib import Path

from memtool.extractors.csv_extractor import extract_csv_file
from memtool.extractors.json_extractor import extract_json_file
from memtool.extractors.md_extractor import extract_markdown_file
from memtool.extractors.pdf_extractor import (
    extract_pdf_details,
    extract_pdf_file,
    extract_pdf_path_a_details,
)
from memtool.extractors.txt_extractor import extract_text_file


FORMAT_DETAILS = {
    ".txt": ("text", "decoded plain text"),
    ".md": ("markdown", "readable source text"),
    ".json": ("json", "flattened path/value lines or chat-style message lines"),
    ".csv": ("csv", "rendered searchable rows or chat-style message rows"),
    ".pdf": ("pdf", "ordinary text PDF pages"),
}


def get_format_details(path: Path) -> tuple[str, str]:
    suffix = path.suffix.lower()
    if suffix not in FORMAT_DETAILS:
        raise ValueError(f"Unsupported file type: {path}")
    return FORMAT_DETAILS[suffix]


def extract_text_content(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".txt":
        return extract_text_file(path)
    if suffix == ".md":
        return extract_markdown_file(path)
    if suffix == ".json":
        return extract_json_file(path)
    if suffix == ".csv":
        return extract_csv_file(path)
    if suffix == ".pdf":
        return extract_pdf_file(path)
    raise ValueError(f"Unsupported file type: {path}")


__all__ = [
    "extract_csv_file",
    "extract_json_file",
    "extract_markdown_file",
    "extract_pdf_details",
    "extract_pdf_file",
    "extract_pdf_path_a_details",
    "extract_text_content",
    "extract_text_file",
    "get_format_details",
]
