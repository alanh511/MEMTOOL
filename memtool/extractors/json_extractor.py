from __future__ import annotations

import json
from pathlib import Path

from memtool.extractors.txt_extractor import decode_text_file


def _render_json_lines(value: object, prefix: str = "") -> list[str]:
    if isinstance(value, dict):
        lines: list[str] = []
        for key, item in value.items():
            next_prefix = f"{prefix}.{key}" if prefix else str(key)
            lines.extend(_render_json_lines(item, next_prefix))
        return lines

    if isinstance(value, list):
        lines: list[str] = []
        for index, item in enumerate(value):
            next_prefix = f"{prefix}[{index}]" if prefix else f"[{index}]"
            lines.extend(_render_json_lines(item, next_prefix))
        return lines

    label = prefix or "value"
    if value is None:
        rendered = "null"
    elif isinstance(value, bool):
        rendered = "true" if value else "false"
    else:
        rendered = str(value)
    return [f"{label}: {rendered}"]


def extract_json_file(path: Path) -> str:
    raw_text = decode_text_file(path)
    parsed = json.loads(raw_text)
    return "\n".join(_render_json_lines(parsed))
