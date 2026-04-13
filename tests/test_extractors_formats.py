from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from memtool.cli import app


FIXTURE_DIR = Path(__file__).parent / "fixtures" / "formats"


def _copy_fixture(tmp_path: Path, fixture_name: str, target_name: str) -> Path:
    source_dir = tmp_path / "docs"
    source_dir.mkdir(exist_ok=True)
    fixture_path = FIXTURE_DIR / fixture_name
    target_path = source_dir / target_name
    target_path.write_text(fixture_path.read_text(encoding="utf-8"), encoding="utf-8")
    return target_path


def test_markdown_fixture_ingests_as_readable_searchable_text(
    memtool_env: Path,
    tmp_path: Path,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    _copy_fixture(tmp_path, "markdown_basic.md", "notes.md")

    assert runner.invoke(app, ["init"]).exit_code == 0

    ingest_result = runner.invoke(app, ["ingest", str(source_dir)])
    search_result = runner.invoke(app, ["search", "banana"])

    assert ingest_result.exit_code == 0
    assert "INDEXED" in ingest_result.stdout
    assert search_result.exit_code == 0
    assert "notes.md" in search_result.stdout
    assert "[banana]" in search_result.stdout


def test_markdown_fixture_keeps_links_code_blocks_and_headings_searchable(
    memtool_env: Path,
    tmp_path: Path,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    _copy_fixture(tmp_path, "markdown_code_links.md", "guide.md")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    link_result = runner.invoke(app, ["search", "banana"])
    code_result = runner.invoke(app, ["search", "rocket"])

    assert link_result.exit_code == 0
    assert "guide.md" in link_result.stdout
    assert "[banana]" in link_result.stdout
    assert code_result.exit_code == 0
    assert "[rocket]" in code_result.stdout.lower()


def test_markdown_empty_fixture_indexes_without_creating_false_hits(
    memtool_env: Path,
    tmp_path: Path,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    _copy_fixture(tmp_path, "markdown_empty.md", "empty.md")

    assert runner.invoke(app, ["init"]).exit_code == 0
    ingest_result = runner.invoke(app, ["ingest", str(source_dir)])
    search_result = runner.invoke(app, ["search", "banana"])

    assert ingest_result.exit_code == 0
    assert "INDEXED" in ingest_result.stdout
    assert search_result.exit_code == 0
    assert "Results: 0 hits." in search_result.stdout


def test_markdown_chat_fixture_stays_searchable_as_readable_transcript_text(
    memtool_env: Path,
    tmp_path: Path,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    _copy_fixture(tmp_path, "markdown_chat.md", "chat.md")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["search", "\"older data\""])

    assert result.exit_code == 0
    assert "chat.md" in result.stdout
    assert "all phrases" in result.stdout.lower()


def test_json_fixture_flattens_keys_and_values_for_search(
    memtool_env: Path,
    tmp_path: Path,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    _copy_fixture(tmp_path, "json_basic.json", "book.json")

    assert runner.invoke(app, ["init"]).exit_code == 0

    ingest_result = runner.invoke(app, ["ingest", str(source_dir)])
    search_result = runner.invoke(app, ["search", "rocket"])

    assert ingest_result.exit_code == 0
    assert "INDEXED" in ingest_result.stdout
    assert search_result.exit_code == 0
    assert "book.json" in search_result.stdout
    assert "chapters" in search_result.stdout.lower()
    assert "[Rocket]" in search_result.stdout or "[rocket]" in search_result.stdout


def test_json_fixture_handles_nested_paths_arrays_booleans_and_nulls(
    memtool_env: Path,
    tmp_path: Path,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    _copy_fixture(tmp_path, "json_nested.json", "state.json")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    rocket_result = runner.invoke(app, ["search", "rocket"])
    true_result = runner.invoke(app, ["search", "true"])
    null_result = runner.invoke(app, ["search", "null"])

    assert rocket_result.exit_code == 0
    assert "chapters" in rocket_result.stdout.lower()
    assert "[rocket]" in rocket_result.stdout.lower()
    assert true_result.exit_code == 0
    assert "published" in true_result.stdout.lower()
    assert null_result.exit_code == 0
    assert "summary" in null_result.stdout.lower()


def test_json_chat_fixture_renders_message_arrays_into_searchable_transcript_lines(
    memtool_env: Path,
    tmp_path: Path,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    _copy_fixture(tmp_path, "json_chat_messages.json", "chat.json")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    search_result = runner.invoke(app, ["search", "memtool.db"])
    role_result = runner.invoke(app, ["search", "assistant"])
    inspect_result = runner.invoke(app, ["inspect", str(source_dir / "chat.json")])

    assert search_result.exit_code == 0
    assert role_result.exit_code == 0
    assert "chat.json" in search_result.stdout
    assert "chat.json" in role_result.stdout
    assert "[memtool].db" in search_result.stdout.lower() or "memtool.db" in search_result.stdout.lower()
    assert inspect_result.exit_code == 0
    assert "render mode:" in inspect_result.stdout.lower()
    assert "rendered:" in inspect_result.stdout.lower()


def test_csv_fixture_renders_predictable_searchable_rows(
    memtool_env: Path,
    tmp_path: Path,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    _copy_fixture(tmp_path, "csv_basic.csv", "chapters.csv")

    assert runner.invoke(app, ["init"]).exit_code == 0

    ingest_result = runner.invoke(app, ["ingest", str(source_dir)])
    search_result = runner.invoke(app, ["search", "rocket"])

    assert ingest_result.exit_code == 0
    assert "INDEXED" in ingest_result.stdout
    assert search_result.exit_code == 0
    assert "chapters.csv" in search_result.stdout
    assert "keyword" in search_result.stdout.lower()
    assert "[rocket]" in search_result.stdout.lower()


def test_csv_fixture_handles_quoted_commas_and_embedded_newlines(
    memtool_env: Path,
    tmp_path: Path,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    _copy_fixture(tmp_path, "csv_quoted.csv", "quoted.csv")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    title_result = runner.invoke(app, ["search", "banana"])
    notes_result = runner.invoke(app, ["search", "second"])

    assert title_result.exit_code == 0
    assert "quoted.csv" in title_result.stdout
    assert "[banana]" in title_result.stdout.lower()
    assert notes_result.exit_code == 0
    assert "[second]" in notes_result.stdout.lower()


def test_csv_chat_fixture_renders_message_rows_with_role_timestamp_and_content(
    memtool_env: Path,
    tmp_path: Path,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    _copy_fixture(tmp_path, "csv_chat_messages.csv", "chat.csv")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    search_result = runner.invoke(app, ["search", "kiwi"])
    role_result = runner.invoke(app, ["search", "assistant"])
    inspect_result = runner.invoke(app, ["inspect", str(source_dir / "chat.csv")])

    assert search_result.exit_code == 0
    assert role_result.exit_code == 0
    assert "chat.csv" in search_result.stdout
    assert "chat.csv" in role_result.stdout
    assert "[kiwi]" in search_result.stdout.lower()
    assert inspect_result.exit_code == 0
    assert "columns: timestamp | role | content" in inspect_result.stdout.lower()
    assert "render mode:" in inspect_result.stdout.lower()


def test_csv_fixtures_without_clean_unique_headers_use_generated_columns(
    memtool_env: Path,
    tmp_path: Path,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    _copy_fixture(tmp_path, "csv_missing_header.csv", "missing_header.csv")
    _copy_fixture(tmp_path, "csv_duplicate_headers.csv", "duplicate_header.csv")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    result = runner.invoke(app, ["inspect", str(source_dir)])

    assert result.exit_code == 0
    assert "col1" in result.stdout.lower()
    assert "col2" in result.stdout.lower()


def test_csv_fixture_skips_blank_rows_and_renumbers_rendered_rows(
    memtool_env: Path,
    tmp_path: Path,
) -> None:
    runner = CliRunner()
    source_dir = tmp_path / "docs"
    csv_path = _copy_fixture(tmp_path, "csv_blank_rows.csv", "blank_rows.csv")

    assert runner.invoke(app, ["init"]).exit_code == 0
    assert runner.invoke(app, ["ingest", str(source_dir)]).exit_code == 0

    inspect_result = runner.invoke(app, ["inspect", str(csv_path)])

    assert inspect_result.exit_code == 0
    assert "row 1:" in inspect_result.stdout.lower()
    assert "row 2:" in inspect_result.stdout.lower()
    assert "row 3:" not in inspect_result.stdout.lower()
