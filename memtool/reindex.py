from __future__ import annotations

from pathlib import Path
import sqlite3

from memtool.config import AppConfig
from memtool.indexer import index_file
from memtool.scanner import scan_files


def reindex_path(
    conn: sqlite3.Connection,
    target: Path,
    config: AppConfig,
) -> list[tuple[Path, str]]:
    resolved_target = target.expanduser().resolve(strict=True)

    if resolved_target.is_dir():
        files = scan_files(resolved_target, config.supported_extensions)
    else:
        if resolved_target.suffix.lower() not in config.supported_extensions:
            raise ValueError(f"Unsupported file type for reindex: {resolved_target}")
        files = [resolved_target]

    results: list[tuple[Path, str]] = []
    for file_path in files:
        result = index_file(
            conn=conn,
            path=file_path,
            chunk_size=config.chunk_size_chars,
            overlap=config.chunk_overlap_chars,
            max_file_size_bytes=config.max_file_size_bytes,
            max_rendered_chars=config.max_rendered_chars,
            force=True,
        )
        results.append((file_path, result))

    return results
