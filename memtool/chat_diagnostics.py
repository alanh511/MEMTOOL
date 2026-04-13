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
