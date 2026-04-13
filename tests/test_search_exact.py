from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from memtool.cli import app
from memtool.paths import normalize_document_path

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "formats"


def test_search_returns_visible_match(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    file_path = source_dir / "test.txt"
    file_path.write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["search", "banana"])

    assert result.exit_code == 0
    assert "memtool search" in result.stdout
    assert "Query:               banana" in result.stdout
    assert "Search Mode:         all terms" in result.stdout
    assert "Match Rules:         required term: banana" in result.stdout
    assert "Ordering:            phrase matches first, then term coverage, then term density, then bm25" in result.stdout
    assert "Grouping:            hits grouped by file" in result.stdout
    assert f"File:                {normalize_document_path(file_path)}" in result.stdout
    assert "File Hits:           1" in result.stdout
    assert "Chunk:               0" in result.stdout
    assert "Hit Reason:          required term: banana" in result.stdout
    assert "[banana]" in result.stdout
    assert "Files Matched:       1" in result.stdout
    assert "Results:             1 hit(s)" in result.stdout
    assert "Summary: hits=1, files=1, mode=all terms." in result.stdout


def test_search_handles_ordinary_punctuation_and_quotes(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    (source_dir / "test.txt").write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["search", 'banana "rocket'])

    assert result.exit_code == 0
    assert "Search Mode:         all terms" in result.stdout
    assert "Match Rules:         required terms: banana, rocket" in result.stdout
    assert "[banana]" in result.stdout
    assert "[rocket]" in result.stdout


def test_search_handles_quoted_phrases_as_phrase_matches(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    file_path = source_dir / "test.txt"
    file_path.write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["search", '"rocket zebra"'])

    assert result.exit_code == 0
    assert "Search Mode:         all phrases" in result.stdout
    assert 'Match Rules:         required phrase: "rocket zebra"' in result.stdout
    assert f"File:                {normalize_document_path(file_path)}" in result.stdout
    assert 'Hit Reason:          required phrase: "rocket zebra"' in result.stdout
    assert "[rocket] [zebra]" in result.stdout or "[rocket zebra]" in result.stdout


def test_search_reports_zero_hits_as_clean_empty_state(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    (source_dir / "test.txt").write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["search", "kiwi"])

    assert result.exit_code == 0
    assert "memtool search" in result.stdout
    assert "Query:               kiwi" in result.stdout
    assert "Search Mode:         all terms" in result.stdout
    assert "Match Rules:         required term: kiwi" in result.stdout
    assert "Results: 0 hits." in result.stdout
    assert "Guidance:            Try fewer terms, a shorter phrase, or `memtool inspect` to review indexed content." in result.stdout
    assert "Summary: hits=0." in result.stdout


def test_search_rejects_query_without_searchable_tokens(memtool_env: Path) -> None:
    runner = CliRunner()
    assert runner.invoke(app, ["init"]).exit_code == 0

    result = runner.invoke(app, ["search", '""'])

    assert result.exit_code == 1
    assert "Search query must include at least one letter or number." in result.stdout


def test_search_shows_chat_context_for_markdown_transcript_hits(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    file_path = source_dir / "chat.md"
    file_path.write_text(
        (FIXTURE_DIR / "markdown_chat.md").read_text(encoding="utf-8"),
        encoding="utf-8",
    )

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["search", "older data"])

    assert result.exit_code == 0
    assert f"File:                {normalize_document_path(file_path)}" in result.stdout
    assert "Chat Context:        [2026-04-13 09:10] User: How do I attach the older data to memtool?" in result.stdout


def test_search_shows_chat_context_for_json_chat_hits(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    file_path = source_dir / "chat.json"
    file_path.write_text(
        (FIXTURE_DIR / "json_chat_messages.json").read_text(encoding="utf-8"),
        encoding="utf-8",
    )

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["search", "memtool.db"])

    assert result.exit_code == 0
    assert f"File:                {normalize_document_path(file_path)}" in result.stdout
    assert "Chat Context:        message 2: | timestamp=2026-04-13T09:11:00 | role=assistant | content=Point memtool at the old state folder or old memtool.db." in result.stdout


def test_search_keeps_generic_files_on_plain_snippet_path(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    (source_dir / "chat.csv").write_text(
        (FIXTURE_DIR / "csv_chat_messages.csv").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    note_path = source_dir / "notes.txt"
    note_path.write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["search", "banana"])

    assert result.exit_code == 0
    assert f"File:                {normalize_document_path(note_path)}" in result.stdout
    assert "Snippet:             [banana] rocket zebra" in result.stdout


def test_search_groups_multiple_hits_from_same_file(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    file_path = source_dir / "chat.txt"
    long_padding = "rocket " * 150
    file_path.write_text(
        "[2026-04-13 09:10] User:\nbanana question\n\n"
        f"{long_padding}\n"
        "[2026-04-13 09:11] Assistant:\nbanana answer\n",
        encoding="utf-8",
    )

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["search", "banana"])

    assert result.exit_code == 0
    assert f"File:                {normalize_document_path(file_path)}" in result.stdout
    assert "File Hits:           2" in result.stdout
    assert result.stdout.count(f"File:                {normalize_document_path(file_path)}") == 1


def test_search_groups_mixed_archive_results_by_file(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    chat_path = source_dir / "chat.csv"
    note_path = source_dir / "notes.txt"
    chat_path.write_text(
        (FIXTURE_DIR / "csv_chat_messages.csv").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    note_path.write_text("memtool.db notes for banana import", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["search", "memtool.db"])

    assert result.exit_code == 0
    assert f"File:                {normalize_document_path(chat_path)}" in result.stdout
    assert f"File:                {normalize_document_path(note_path)}" in result.stdout
    assert "Chat Context:" in result.stdout
    assert "Files Matched:       2" in result.stdout


def test_search_orders_denser_exact_matches_before_looser_matches(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    dense_path = source_dir / "dense.txt"
    loose_path = source_dir / "loose.txt"
    dense_path.write_text("banana rocket banana rocket zebra", encoding="utf-8")
    loose_path.write_text("banana x x x rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["search", "banana rocket"])

    assert result.exit_code == 0
    dense_index = result.stdout.index(f"File:                {normalize_document_path(dense_path)}")
    loose_index = result.stdout.index(f"File:                {normalize_document_path(loose_path)}")
    assert dense_index < loose_index


def test_search_orders_repeated_phrase_hits_before_single_phrase_hits(memtool_env: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    phrase_path = source_dir / "phrase.txt"
    term_path = source_dir / "single.txt"
    phrase_path.write_text("banana rocket zebra banana rocket", encoding="utf-8")
    term_path.write_text("banana rocket zebra", encoding="utf-8")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["search", '"banana rocket"'])

    assert result.exit_code == 0
    phrase_index = result.stdout.index(f"File:                {normalize_document_path(phrase_path)}")
    term_index = result.stdout.index(f"File:                {normalize_document_path(term_path)}")
    assert phrase_index < term_index
