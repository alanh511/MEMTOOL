from __future__ import annotations

from pathlib import Path

from memtool.extractors.csv_extractor import extract_csv_file
from memtool.extractors.json_extractor import extract_json_file
from memtool.extractors.md_extractor import extract_markdown_file

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "formats"


def _fixture_path(name: str) -> Path:
    return FIXTURE_DIR / name


def test_json_extractor_renders_nested_paths_distinctly_from_fixture() -> None:
    path = _fixture_path("json_nested.json")

    text = extract_json_file(path)

    assert "book.name: Banana Guide" in text
    assert "book.published: true" in text
    assert "book.summary: null" in text
    assert "chapters[0].name: Rocket Intro" in text
    assert "chapters[1].name: Zebra Notes" in text


def test_csv_extractor_handles_headers_quotes_and_blank_rows_from_fixture() -> None:
    path = _fixture_path("csv_quoted.csv")

    text = extract_csv_file(path)

    assert "columns: title | notes" in text
    assert "row 1: title=Banana, Rocket | notes=first line second line" in text
    assert "row 2:" not in text


def test_csv_extractor_uses_generated_columns_without_unique_headers_from_fixture() -> None:
    path = _fixture_path("csv_duplicate_headers.csv")

    text = extract_csv_file(path)

    assert "columns:" not in text
    assert "row 1: col1=name | col2=name" in text
    assert "row 2: col1=banana | col2=rocket" in text


def test_markdown_extractor_preserves_readable_source_text_from_fixture() -> None:
    path = _fixture_path("markdown_code_links.md")

    text = extract_markdown_file(path)

    assert "# Intro" in text
    assert "banana-tool" in text
    assert "rocket_value = True" in text
