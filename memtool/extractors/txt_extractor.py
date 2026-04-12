from __future__ import annotations

from pathlib import Path


def decode_text_file(path: Path) -> str:
    raw_bytes = path.read_bytes()
    # Prefer utf-8-sig first so PowerShell-created UTF-8 files do not leak a BOM
    # into indexed content or operator-facing output on Windows consoles.
    for encoding in ("utf-8-sig", "utf-8", "cp1252"):
        try:
            return raw_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue

    raise ValueError(
        f"Unable to decode text file: {path} using utf-8, utf-8-sig, or cp1252."
    )


def extract_text_file(path: Path) -> str:
    return decode_text_file(path)
