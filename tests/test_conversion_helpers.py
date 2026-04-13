from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent.parent / "scripts"


def _powershell_exe() -> str:
    return shutil.which("powershell") or shutil.which("pwsh") or "powershell"


def test_normalize_chat_transcript_helper_rewrites_common_separator_patterns(tmp_path: Path) -> None:
    input_path = tmp_path / "messy_chat.txt"
    output_path = tmp_path / "normalized_chat.md"
    input_path.write_text(
        "2026-04-13 09:10 - user - How do I attach the older data?\n"
        "Assistant (2026-04-13 09:11) - Point memtool at the old state folder.\n",
        encoding="utf-8",
    )

    subprocess.run(
        [
            _powershell_exe(),
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(SCRIPT_DIR / "normalize_chat_transcript.ps1"),
            "-InputPath",
            str(input_path),
            "-OutputPath",
            str(output_path),
            "-Title",
            "Normalized Project Notes",
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    rendered = output_path.read_text(encoding="utf-8-sig")
    assert "# Chat Export: Normalized Project Notes" in rendered
    assert "[2026-04-13 09:10] User:" in rendered
    assert "How do I attach the older data?" in rendered
    assert "[2026-04-13 09:11] Assistant:" in rendered
    assert "Point memtool at the old state folder." in rendered


def test_split_chat_blocks_helper_creates_one_file_per_explicit_block(tmp_path: Path) -> None:
    input_path = tmp_path / "combined_chat.txt"
    output_dir = tmp_path / "split_chat"
    input_path.write_text(
        "[2026-04-13 09:10] User:\nOne conversation\n---\n[2026-04-13 10:00] User:\nSecond conversation\n",
        encoding="utf-8",
    )

    subprocess.run(
        [
            _powershell_exe(),
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(SCRIPT_DIR / "split_chat_blocks.ps1"),
            "-InputPath",
            str(input_path),
            "-OutputDirectory",
            str(output_dir),
            "-BaseName",
            "chat",
            "-TitlePrefix",
            "Project Chat",
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    first = (output_dir / "chat-01.md").read_text(encoding="utf-8-sig")
    second = (output_dir / "chat-02.md").read_text(encoding="utf-8-sig")

    assert "# Chat Export: Project Chat 1" in first
    assert "One conversation" in first
    assert "# Chat Export: Project Chat 2" in second
    assert "Second conversation" in second
