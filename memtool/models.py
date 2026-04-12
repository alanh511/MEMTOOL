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


@dataclass(slots=True)
class ChunkPreview:
    chunk_index: int
    preview: str


@dataclass(slots=True)
class DocumentInspection:
    path: str
    status: str
    file_hash: str
    indexed_time: str | None
    chunk_count: int
    searchable: bool
    chunk_previews: list[ChunkPreview]
