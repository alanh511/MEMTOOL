from __future__ import annotations

from pathlib import Path

from memtool.extractors.csv_extractor import extract_csv_file
from memtool.extractors.json_extractor import extract_json_file
from memtool.extractors.md_extractor import extract_markdown_file
from memtool.extractors.txt_extractor import extract_text_file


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
    raise ValueError(f"Unsupported file type: {path}")


__all__ = [
    "extract_csv_file",
    "extract_json_file",
    "extract_markdown_file",
    "extract_text_content",
    "extract_text_file",
]
