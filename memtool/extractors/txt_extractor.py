from __future__ import annotations

from pathlib import Path


def decode_text_file(path: Path) -> str:
    raw_bytes = path.read_bytes()
    for encoding in ("utf-8", "utf-8-sig", "cp1252"):
        try:
            return raw_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue

    raise ValueError(
        f"Unable to decode text file: {path} using utf-8, utf-8-sig, or cp1252."
    )


def extract_text_file(path: Path) -> str:
    return decode_text_file(path)
