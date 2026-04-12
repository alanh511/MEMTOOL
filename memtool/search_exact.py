from __future__ import annotations

import re
import sqlite3

from memtool.models import SearchHit


TOKEN_PATTERN = re.compile(r"\w+", flags=re.UNICODE)


def build_safe_query(query: str) -> str:
    stripped = query.strip()
    if not stripped:
        raise ValueError("Search query must not be empty.")

    tokens = TOKEN_PATTERN.findall(stripped)
    if not tokens:
        raise ValueError("Search query must include at least one letter or number.")

    return " AND ".join(f'"{token}"' for token in tokens)


def search_exact(conn: sqlite3.Connection, query: str, limit: int = 10) -> list[SearchHit]:
    safe_query = build_safe_query(query)

    try:
        rows = conn.execute(
            """
            SELECT d.path, c.chunk_index, snippet(chunk_fts, 0, '[', ']', '...', 12) AS snippet
            FROM chunk_fts
            JOIN chunks c ON c.id = chunk_fts.rowid
            JOIN documents d ON d.id = c.document_id
            WHERE chunk_fts MATCH ?
            LIMIT ?
            """,
            (safe_query, limit),
        ).fetchall()
    except sqlite3.OperationalError as exc:
        raise ValueError("Search query could not be parsed safely.") from exc

    return [
        SearchHit(
            path=row["path"],
            chunk_index=row["chunk_index"],
            snippet=row["snippet"],
        )
        for row in rows
    ]
