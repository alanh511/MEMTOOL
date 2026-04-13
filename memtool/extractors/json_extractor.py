from __future__ import annotations

import json
from pathlib import Path

from memtool.extractors.txt_extractor import decode_text_file


CONTENT_KEYS = ("content", "text", "message", "body")
ROLE_KEYS = ("role", "speaker", "author", "sender", "user", "name")
TIMESTAMP_KEYS = ("timestamp", "time", "created_at", "sent_at", "date")


def _normalize_inline_text(value: object) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    return " ".join(str(value).split())


def _find_first_key(record: dict[str, object], candidates: tuple[str, ...]) -> str | None:
    lowered = {key.lower(): key for key in record}
    for candidate in candidates:
        if candidate in lowered:
            return lowered[candidate]
    return None


def _render_chat_messages(value: object) -> list[str] | None:
    if not isinstance(value, list) or not value:
        return None
    if not all(isinstance(item, dict) for item in value):
        return None

    messages: list[dict[str, object]] = value
    content_hits = sum(
        1 for item in messages if _find_first_key(item, CONTENT_KEYS) is not None
    )
    if content_hits < max(1, len(messages) // 2):
        return None

    lines: list[str] = []
    for index, message in enumerate(messages, start=1):
        content_key = _find_first_key(message, CONTENT_KEYS)
        if content_key is None:
            continue

        parts = [f"message {index}:"]

        timestamp_key = _find_first_key(message, TIMESTAMP_KEYS)
        if timestamp_key is not None:
            parts.append(f"timestamp={_normalize_inline_text(message[timestamp_key])}")

        role_key = _find_first_key(message, ROLE_KEYS)
        if role_key is not None:
            parts.append(f"role={_normalize_inline_text(message[role_key])}")

        parts.append(f"content={_normalize_inline_text(message[content_key])}")
        lines.append(" | ".join(parts))

    return lines or None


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
    chat_lines = _render_chat_messages(parsed)
    if chat_lines is not None:
        return "\n".join(chat_lines)
    return "\n".join(_render_json_lines(parsed))
