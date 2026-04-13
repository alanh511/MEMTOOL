from __future__ import annotations

from pathlib import Path

from memtool.extractors.csv_extractor import extract_csv_file
from memtool.extractors.json_extractor import extract_json_file
from memtool.extractors.md_extractor import extract_markdown_file
from memtool.extractors.txt_extractor import decode_text_file, extract_text_file


def test_decode_text_file_strips_utf8_bom(tmp_path: Path) -> None:
    path = tmp_path / "bom.txt"
    path.write_bytes("banana rocket".encode("utf-8-sig"))

    assert decode_text_file(path) == "banana rocket"


def test_extract_markdown_file_strips_utf8_bom(tmp_path: Path) -> None:
    path = tmp_path / "bom.md"
    path.write_bytes("# Heading\nbanana".encode("utf-8-sig"))

    assert extract_markdown_file(path).startswith("# Heading")


def test_extract_json_file_strips_utf8_bom(tmp_path: Path) -> None:
    path = tmp_path / "bom.json"
    path.write_bytes('{"title": "banana"}'.encode("utf-8-sig"))

    assert extract_json_file(path) == "title: banana"


def test_extract_csv_file_strips_utf8_bom(tmp_path: Path) -> None:
    path = tmp_path / "bom.csv"
    path.write_bytes("name,keyword\none,banana\n".encode("utf-8-sig"))

    assert "columns: name | keyword" in extract_csv_file(path)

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


def test_json_extractor_renders_chat_like_message_arrays_as_transcript_lines() -> None:
    path = _fixture_path("json_chat_messages.json")

    text = extract_json_file(path)

    assert "message 1: | timestamp=2026-04-13T09:10:00 | role=user | content=How do I attach the older data to memtool?" in text
    assert "message 2: | timestamp=2026-04-13T09:11:00 | role=assistant | content=Point memtool at the old state folder or old memtool.db." in text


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


def test_csv_extractor_renders_chat_like_rows_as_message_lines() -> None:
    path = _fixture_path("csv_chat_messages.csv")

    text = extract_csv_file(path)

    assert "columns: timestamp | role | content" in text
    assert "message 1: | timestamp=2026-04-13 09:10 | role=user | content=How do I attach the older data to memtool?" in text
    assert "message 3: | timestamp=2026-04-13 09:12 | role=user | content=What about kiwi search after import?" in text


def test_markdown_extractor_preserves_readable_source_text_from_fixture() -> None:
    path = _fixture_path("markdown_code_links.md")

    text = extract_markdown_file(path)

    assert "# Intro" in text
    assert "banana-tool" in text
    assert "rocket_value = True" in text


def test_text_extractor_preserves_plain_chat_transcript_lines_from_fixture() -> None:
    path = _fixture_path("text_chat.txt")

    text = extract_text_file(path)

    assert "[2026-04-13 09:10] User:" in text
    assert "What about kiwi search after import?" in text
