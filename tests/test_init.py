from __future__ import annotations

import os
from pathlib import Path

import pytest
from typer.testing import CliRunner

from memtool.logger import get_logger
from memtool.paths import get_app_dir, get_log_path
from memtool.cli import app


def test_init_creates_local_state(memtool_env: Path) -> None:
    runner = CliRunner()

    result = runner.invoke(app, ["init"])

    assert result.exit_code == 0
    assert memtool_env.exists()
    assert (memtool_env / "logs").exists()
    assert (memtool_env / "memtool.db").exists()
    assert "Initialized memtool at:" in result.stdout


@pytest.mark.parametrize(
    "command",
    [
        ["ingest", "C:\\tmp"],
        ["status"],
        ["search", "banana"],
        ["reset", "--yes"],
    ],
)
def test_missing_init_returns_clear_message(memtool_env: Path, command: list[str]) -> None:
    runner = CliRunner()

    result = runner.invoke(app, command)

    assert result.exit_code == 1
    assert "memtool is not initialized; run `memtool init`." in result.stdout


def test_default_app_dir_is_stable_across_working_directories(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runner = CliRunner()
    local_appdata = tmp_path / "localappdata"
    source_dir = tmp_path / "docs"
    first_cwd = tmp_path / "first"
    second_cwd = tmp_path / "second"
    source_dir.mkdir()
    first_cwd.mkdir()
    second_cwd.mkdir()
    (source_dir / "test.txt").write_text("banana rocket zebra", encoding="utf-8")

    monkeypatch.delenv("MEMTOOL_HOME", raising=False)
    monkeypatch.delenv("MEMTOOL_DB", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(local_appdata))

    monkeypatch.chdir(first_cwd)
    init_result = runner.invoke(app, ["init"])
    assert init_result.exit_code == 0
    assert get_app_dir() == (local_appdata / "memtool").resolve()

    ingest_result = runner.invoke(app, ["ingest", str(source_dir)])
    assert ingest_result.exit_code == 0

    monkeypatch.chdir(second_cwd)
    status_result = runner.invoke(app, ["status"])

    assert status_result.exit_code == 0
    assert "Documents:           1" in status_result.stdout


def test_invalid_memtool_db_path_fails_clearly(
    memtool_env: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runner = CliRunner()
    monkeypatch.setenv("MEMTOOL_DB", "nested/memtool.db")

    result = runner.invoke(app, ["init"])

    assert result.exit_code == 1
    assert "MEMTOOL_DB must be a filename only" in result.stdout


def test_logger_retargets_when_app_dir_changes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first_home = tmp_path / "one"
    second_home = tmp_path / "two"

    monkeypatch.setenv("MEMTOOL_HOME", str(first_home))
    first_logger = get_logger(get_log_path())
    first_logger.info("first-home")
    for handler in first_logger.handlers:
        handler.flush()

    monkeypatch.setenv("MEMTOOL_HOME", str(second_home))
    second_logger = get_logger(get_log_path())
    second_logger.info("second-home")
    for handler in second_logger.handlers:
        handler.flush()

    first_log = (first_home / "logs" / "memtool.log").read_text(encoding="utf-8")
    second_log = (second_home / "logs" / "memtool.log").read_text(encoding="utf-8")

    assert "first-home" in first_log
    assert "second-home" not in first_log
    assert "second-home" in second_log
