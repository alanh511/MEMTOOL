from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class Chunk:
    chunk_index: int
    text: str


@dataclass(slots=True)
class SearchHit:
    path: str
    chunk_index: int
    snippet: str
    chat_context: str | None


@dataclass(slots=True)
class SearchPlan:
    raw_query: str
    terms: list[str]
    phrases: list[str]
    safe_query: str

    @property
    def mode_label(self) -> str:
        if self.phrases and self.terms:
            return "all phrases and terms"
        if self.phrases:
            return "all phrases"
        return "all terms"

    @property
    def match_reason(self) -> str:
        parts: list[str] = []
        if self.phrases:
            quoted = ", ".join(f'"{phrase}"' for phrase in self.phrases)
            parts.append(f"phrases={quoted}")
        if self.terms:
            parts.append(f"terms={', '.join(self.terms)}")
        return "; ".join(parts)


@dataclass(slots=True)
class ChunkPreview:
    chunk_index: int
    start_char: int
    end_char: int
    char_count: int
    preview: str
    preview_truncated: bool


@dataclass(slots=True)
class IndexingResult:
    action: str
    path: str
    normalized_path: str
    format_name: str
    status: str
    rendered_chars: int
    original_rendered_chars: int
    chunk_count: int
    chunk_size: int
    chunk_overlap: int
    large_content: bool
    limit_applied: bool
    limit_reason: str
    file_size_bytes: int
    chat_shape: str | None
    conversation_blocks: int | None
    timestamp_role_lines: bool


@dataclass(slots=True)
class DocumentInspection:
    path: str
    filename: str
    format_name: str
    render_mode: str
    status: str
    status_detail: str
    file_hash: str
    file_size_bytes: int
    indexed_time: str | None
    rendered_chars: int
    chunk_count: int
    chunk_size: int
    chunk_overlap: int
    large_content: bool
    preview_limit: int
    preview_char_limit: int
    previews_truncated: bool
    searchable: bool
    chat_shape: str | None
    conversation_blocks: int | None
    timestamp_role_lines: bool
    chunk_previews: list[ChunkPreview]


@dataclass(slots=True)
class RepairReport:
    before_healthy: bool
    after_healthy: bool
    restored_triggers: list[str]
    rebuilt_fts: bool
    before_missing_document_rows: int
    before_missing_fts_rows: int
    before_orphaned_fts_rows: int
    after_missing_document_rows: int
    after_missing_fts_rows: int
    after_orphaned_fts_rows: int
    before_fts_rows: int
    after_fts_rows: int
    remaining_guidance: list[str]
