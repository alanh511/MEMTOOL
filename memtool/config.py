from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class AppConfig:
    app_dir_name: str = ".memtool"
    db_name: str = "memtool.db"
    log_dir_name: str = "logs"
    chunk_size_chars: int = 800
    chunk_overlap_chars: int = 120
    supported_extensions: tuple[str, ...] = (".txt", ".md", ".json", ".csv")
    embedding_enabled: bool = False
    embedding_model_name: str = ""
