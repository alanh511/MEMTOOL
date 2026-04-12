from __future__ import annotations

import os
from pathlib import Path


DEFAULT_HOME = ".memtool"
DEFAULT_DB_NAME = "memtool.db"
DEFAULT_LOG_DIR = "logs"


class PathConfigError(ValueError):
    """Raised when memtool path configuration is invalid."""


def _resolve_path(path: Path) -> Path:
    return path.expanduser().resolve(strict=False)


def _default_home_dir() -> Path:
    local_appdata = os.environ.get("LOCALAPPDATA")
    if local_appdata:
        return Path(local_appdata) / "memtool"
    return Path.home() / DEFAULT_HOME


def get_app_dir() -> Path:
    raw = os.environ.get("MEMTOOL_HOME")
    path = Path(raw) if raw else _default_home_dir()
    return _resolve_path(path)


def _validate_db_name(db_name: str) -> str:
    if not db_name.strip():
        raise PathConfigError("MEMTOOL_DB must not be empty.")

    candidate = Path(db_name)
    if candidate.is_absolute() or candidate.parent != Path("."):
        raise PathConfigError(
            "MEMTOOL_DB must be a filename only, not a path. "
            "Use MEMTOOL_HOME to control the app directory."
        )
    return candidate.name


def get_db_path() -> Path:
    db_name = _validate_db_name(os.environ.get("MEMTOOL_DB", DEFAULT_DB_NAME))
    return _resolve_path(get_app_dir() / db_name)


def get_logs_dir() -> Path:
    return _resolve_path(get_app_dir() / DEFAULT_LOG_DIR)


def get_log_path() -> Path:
    return _resolve_path(get_logs_dir() / "memtool.log")


def normalize_document_path(path: Path) -> str:
    resolved = _resolve_path(path)
    normalized = os.path.normpath(str(resolved))
    return os.path.normcase(normalized)
