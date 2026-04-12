from __future__ import annotations

from memtool.models import Chunk


def is_large_rendered_content(rendered_chars: int, chunk_size: int) -> bool:
    if chunk_size <= 0:
        return False
    return rendered_chars >= chunk_size * 4


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[Chunk]:
    if not text:
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0")
    if overlap < 0:
        raise ValueError("overlap must be >= 0")
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    chunks: list[Chunk] = []
    start = 0
    index = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunks.append(Chunk(chunk_index=index, text=text[start:end]))
        if end == len(text):
            break
        start = end - overlap
        index += 1

    return chunks
