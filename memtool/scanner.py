from __future__ import annotations

from pathlib import Path


def scan_files(root: Path, supported_extensions: tuple[str, ...]) -> list[Path]:
    files = [
        path
        for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in supported_extensions
    ]
    return sorted(files)
