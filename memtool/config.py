from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class AppConfig:
    app_dir_name: str = ".memtool"
    db_name: str = "memtool.db"
    log_dir_name: str = "logs"
    chunk_size_chars: int = 800
    chunk_overlap_chars: int = 120
    max_file_size_bytes: int = 1_000_000
    max_rendered_chars: int = 100_000
    supported_extensions: tuple[str, ...] = (".txt", ".md", ".json", ".csv", ".pdf")
    embedding_enabled: bool = False
    embedding_model_name: str = ""
