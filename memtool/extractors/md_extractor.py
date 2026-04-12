from __future__ import annotations

from pathlib import Path

from memtool.extractors.txt_extractor import decode_text_file


def extract_markdown_file(path: Path) -> str:
    return decode_text_file(path)
