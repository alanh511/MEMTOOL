from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from memtool.cli import app
from memtool.paths import normalize_document_path

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "formats"


def _fixture_path(name: str) -> Path:
    return FIXTURE_DIR / name


def test_inspect_file_shows_document_state(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    file_path = source_dir / "test.txt"
    file_path.write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["inspect", str(file_path)])

    assert result.exit_code == 0
    assert "memtool inspect" in result.stdout
    assert "Results:             1 document(s)" in result.stdout
    assert "File:         test.txt" in result.stdout
    assert "Format:       text" in result.stdout
    assert "Render Mode:  decoded plain text" in result.stdout
    assert f"Path:         {normalize_document_path(file_path)}" in result.stdout
    assert "Status:       indexed" in result.stdout
    assert "Status Note:  none" in result.stdout
    assert "Rendered:     19 char(s)" in result.stdout
    assert "Chunks:       1" in result.stdout
    assert "Chunking:     size=800 overlap=120" in result.stdout
    assert "Preview:      first 5 chunk(s), 80 char(s) each" in result.stdout
    assert "Chunk Note:   rendered content fits normal chunking expectations" in result.stdout
    assert "Preview Note: full chunk preview set shown" in result.stdout
    assert "Searchable:   yes" in result.stdout
    assert "Chunk 0:     chars=19 range=0-18 banana rocket zebra" in result.stdout
    assert "Summary: documents=1." in result.stdout


def test_inspect_directory_lists_matching_documents(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    (source_dir / "a.txt").write_text("alpha beta", encoding="utf-8")
    (source_dir / "b.txt").write_text("gamma delta", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["inspect", str(source_dir)])

    assert result.exit_code == 0
    assert "Results:             2 document(s)" in result.stdout
    assert "a.txt" in result.stdout
    assert "b.txt" in result.stdout
    assert "Summary: documents=2." in result.stdout


def test_inspect_shows_multi_format_rendering_details(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    (source_dir / "guide.md").write_text("# Intro\nbanana link\n", encoding="utf-8")
    (source_dir / "state.json").write_text('{"book": {"title": "Rocket Manual"}}', encoding="utf-8")
    (source_dir / "rows.csv").write_text("name,keyword\none,banana\n", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["inspect", str(source_dir)])

    assert result.exit_code == 0
    assert "Format:       markdown" in result.stdout
    assert "Render Mode:  readable source text" in result.stdout
    assert "Format:       json" in result.stdout
    assert "Render Mode:  flattened path/value lines" in result.stdout
    assert "Format:       csv" in result.stdout
    assert "Render Mode:  rendered searchable rows" in result.stdout


def test_inspect_warns_when_rendered_content_spans_many_chunks(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    large_text = ("banana " * 600).strip()
    file_path = source_dir / "large.txt"
    file_path.write_text(large_text, encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["inspect", str(file_path)])

    assert result.exit_code == 0
    assert "Chunk Note:   large rendered content spans multiple chunks" in result.stdout
    assert "Preview Note: showing first 5 of" in result.stdout


def test_inspect_marks_truncated_chunk_preview_text(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    long_line = "banana " * 40
    file_path = source_dir / "preview.txt"
    file_path.write_text(long_line, encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["inspect", str(file_path)])

    assert result.exit_code == 0
    assert "[preview truncated]" in result.stdout


def test_inspect_reports_single_conversation_diagnostics_for_chat_json(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    file_path = source_dir / "chat.json"
    file_path.write_text(
        _fixture_path("json_chat_messages.json").read_text(encoding="utf-8"),
        encoding="utf-8",
    )

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["inspect", str(file_path)])

    assert result.exit_code == 0
    assert "Chat Shape:   one conversation" in result.stdout
    assert "Chat Blocks:  1" in result.stdout
    assert "Chat Lines:   timestamp/role style lines detected" in result.stdout


def test_inspect_reports_multiple_conversation_blocks_for_chat_transcript(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    file_path = source_dir / "multi.txt"
    file_path.write_text(
        _fixture_path("text_chat_multi_block.txt").read_text(encoding="utf-8"),
        encoding="utf-8",
    )

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["inspect", str(file_path)])

    assert result.exit_code == 0
    assert "Chat Shape:   multiple conversation blocks" in result.stdout
    assert "Chat Blocks:  2" in result.stdout
    assert "Chat Lines:   timestamp/role style lines detected" in result.stdout
