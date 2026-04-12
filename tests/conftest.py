from __future__ import annotations

import logging
from pathlib import Path

import pytest


@pytest.fixture()
def memtool_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    app_dir = tmp_path / ".memtool"
    monkeypatch.setenv("MEMTOOL_HOME", str(app_dir))
    monkeypatch.delenv("MEMTOOL_DB", raising=False)
    monkeypatch.delenv("MEMTOOL_LOG_LEVEL", raising=False)
    return app_dir


@pytest.fixture(autouse=True)
def reset_memtool_logger() -> None:
    logger = logging.getLogger("memtool")
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()
    yield
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()
