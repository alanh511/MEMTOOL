from __future__ import annotations

import csv
from io import StringIO
from pathlib import Path

from memtool.extractors.txt_extractor import decode_text_file


def _use_header(first_row: list[str]) -> bool:
    cleaned = [cell.strip() for cell in first_row]
    return bool(cleaned) and all(cleaned) and len(set(cleaned)) == len(cleaned)


def _normalize_cell(value: str) -> str:
    return " ".join(value.split())


def _is_blank_row(row: list[str]) -> bool:
    return not row or all(not cell.strip() for cell in row)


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
        parts = [
            f"{header}={_normalize_cell(value)}"
            for header, value in zip(headers, padded)
        ]
        lines.append(f"row {rendered_row_number}: {' | '.join(parts)}")

    return "\n".join(lines)
