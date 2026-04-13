from __future__ import annotations

import csv
from io import StringIO
from pathlib import Path

from memtool.extractors.txt_extractor import decode_text_file

CONTENT_HEADERS = ("content", "text", "message", "body")
ROLE_HEADERS = ("role", "speaker", "author", "sender", "user", "name")
TIMESTAMP_HEADERS = ("timestamp", "time", "created_at", "sent_at", "date")


def _use_header(first_row: list[str]) -> bool:
    cleaned = [cell.strip() for cell in first_row]
    return bool(cleaned) and all(cleaned) and len(set(cleaned)) == len(cleaned)


def _normalize_cell(value: str) -> str:
    return " ".join(value.split())


def _is_blank_row(row: list[str]) -> bool:
    return not row or all(not cell.strip() for cell in row)


def _find_header_index(headers: list[str], candidates: tuple[str, ...]) -> int | None:
    lowered = [header.strip().lower() for header in headers]
    for candidate in candidates:
        if candidate in lowered:
            return lowered.index(candidate)
    return None


def _render_chat_row(
    rendered_row_number: int,
    headers: list[str],
    row: list[str],
) -> str | None:
    content_index = _find_header_index(headers, CONTENT_HEADERS)
    if content_index is None or content_index >= len(row):
        return None

    parts = [f"message {rendered_row_number}:"]

    timestamp_index = _find_header_index(headers, TIMESTAMP_HEADERS)
    if timestamp_index is not None and timestamp_index < len(row):
        timestamp = _normalize_cell(row[timestamp_index])
        if timestamp:
            parts.append(f"timestamp={timestamp}")

    role_index = _find_header_index(headers, ROLE_HEADERS)
    if role_index is not None and role_index < len(row):
        role = _normalize_cell(row[role_index])
        if role:
            parts.append(f"role={role}")

    content = _normalize_cell(row[content_index])
    parts.append(f"content={content}")
    return " | ".join(parts)


def extract_csv_file(path: Path) -> str:
    raw_text = decode_text_file(path)
    reader = csv.reader(StringIO(raw_text))
    rows = [row for row in reader]

    if not rows:
        return ""

    lines: list[str] = []
    start_index = 0

    if _use_header(rows[0]):
        headers = [cell.strip() for cell in rows[0]]
        lines.append(f"columns: {' | '.join(headers)}")
        start_index = 1
    else:
        headers = [f"col{index + 1}" for index in range(len(rows[0]))]

    rendered_row_number = 0
    for row in rows[start_index:]:
        if _is_blank_row(row):
            continue
        rendered_row_number += 1
        padded = row + [""] * max(0, len(headers) - len(row))
        chat_row = None
        if start_index == 1:
            chat_row = _render_chat_row(rendered_row_number, headers, padded)
        if chat_row is not None:
            lines.append(chat_row)
            continue
        parts = [
            f"{header}={_normalize_cell(value)}"
            for header, value in zip(headers, padded)
        ]
        lines.append(f"row {rendered_row_number}: {' | '.join(parts)}")

    return "\n".join(lines)
