from __future__ import annotations

from dataclasses import dataclass
import re


CHAT_MESSAGE_PATTERN = re.compile(
    r"^message\s+\d+:\s*\|\s*timestamp=.*\|\s*role=.*\|\s*content=.*$",
    re.IGNORECASE,
)
TIMESTAMP_ROLE_LINE_PATTERN = re.compile(
    r"^\[\d{4}-\d{2}-\d{2}[^\]]*\]\s*[^:]{1,40}:\s*$",
    re.IGNORECASE,
)
CONVERSATION_BLOCK_PATTERN = re.compile(
    r"^(?:#\s*)?(?:chat(?:\s+export)?|conversation|thread)(?:\s*[:#-].*)?$",
    re.IGNORECASE,
)


@dataclass(slots=True)
class ChatDiagnostics:
    chat_shape: str | None
    conversation_blocks: int | None
    timestamp_role_lines: bool

    @property
    def is_chat_like(self) -> bool:
        return self.chat_shape is not None

    @property
    def summary_label(self) -> str:
        if self.chat_shape is None:
            return "generic"
        if self.chat_shape == "one conversation":
            return "chat-like, one conversation"
        return "chat-like, multiple blocks"


def analyze_chat_shape(text: str, format_name: str) -> ChatDiagnostics:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return ChatDiagnostics(
            chat_shape=None,
            conversation_blocks=None,
            timestamp_role_lines=False,
        )

    timestamp_role_lines = any(
        TIMESTAMP_ROLE_LINE_PATTERN.match(line) or CHAT_MESSAGE_PATTERN.match(line)
        for line in lines
    )
    conversation_blocks = sum(
        1 for line in lines if CONVERSATION_BLOCK_PATTERN.match(line)
    )

    if conversation_blocks >= 2:
        return ChatDiagnostics(
            chat_shape="multiple conversation blocks",
            conversation_blocks=conversation_blocks,
            timestamp_role_lines=timestamp_role_lines,
        )

    if conversation_blocks == 1 and (
        timestamp_role_lines or format_name in {"json", "csv", "markdown", "text"}
    ):
        return ChatDiagnostics(
            chat_shape="one conversation",
            conversation_blocks=1,
            timestamp_role_lines=timestamp_role_lines,
        )

    if timestamp_role_lines:
        return ChatDiagnostics(
            chat_shape="one conversation",
            conversation_blocks=1,
            timestamp_role_lines=True,
        )

    return ChatDiagnostics(
        chat_shape=None,
        conversation_blocks=None,
        timestamp_role_lines=False,
    )


def find_chat_search_context(text: str, terms: list[str], phrases: list[str]) -> str | None:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return None

    lowered_terms = [term.lower() for term in terms]
    lowered_phrases = [phrase.lower() for phrase in phrases]

    def score(line: str) -> int:
        lowered = line.lower()
        phrase_hits = sum(1 for phrase in lowered_phrases if phrase in lowered)
        term_hits = sum(1 for term in lowered_terms if term in lowered)
        return phrase_hits * 100 + term_hits

    best_context: str | None = None
    best_score = 0
    for index, line in enumerate(lines):
        line_score = score(line)
        if line_score <= 0:
            continue
        if CHAT_MESSAGE_PATTERN.match(line):
            context = line
        elif TIMESTAMP_ROLE_LINE_PATTERN.match(line):
            context = line
        elif index > 0 and TIMESTAMP_ROLE_LINE_PATTERN.match(lines[index - 1]):
            context = f"{lines[index - 1]} {line}"
        else:
            continue

        if line_score > best_score:
            best_score = line_score
            best_context = context
    return best_context
