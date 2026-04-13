from __future__ import annotations

import re
import sqlite3

from memtool.chat_diagnostics import find_chat_search_context
from memtool.models import SearchHit, SearchPlan


TOKEN_PATTERN = re.compile(r"\w+", flags=re.UNICODE)
PHRASE_PATTERN = re.compile(r'"([^"\r\n]+)"')


def _quote_fts_term(value: str) -> str:
    return f'"{value.replace("\"", "\"\"")}"'


def build_search_plan(query: str) -> SearchPlan:
    stripped = query.strip()
    if not stripped:
        raise ValueError("Search query must not be empty.")

    phrases = [phrase.strip() for phrase in PHRASE_PATTERN.findall(stripped) if phrase.strip()]
    query_without_phrases = PHRASE_PATTERN.sub(" ", stripped)
    terms = TOKEN_PATTERN.findall(query_without_phrases)

    if not phrases and not terms:
        raise ValueError("Search query must include at least one letter or number.")

    safe_parts = [_quote_fts_term(phrase) for phrase in phrases]
    safe_parts.extend(_quote_fts_term(term) for term in terms)
    return SearchPlan(
        raw_query=query,
        terms=terms,
        phrases=phrases,
        safe_query=" AND ".join(safe_parts),
    )


def search_exact(
    conn: sqlite3.Connection,
    query: str,
    limit: int = 10,
) -> tuple[SearchPlan, list[SearchHit]]:
    plan = build_search_plan(query)

    try:
        rows = conn.execute(
            """
            SELECT d.path, d.filename, c.chunk_index, c.text,
                   snippet(chunk_fts, 0, '[', ']', '...', 12) AS snippet
            FROM chunk_fts
            JOIN chunks c ON c.id = chunk_fts.rowid
            JOIN documents d ON d.id = c.document_id
            WHERE chunk_fts MATCH ?
            LIMIT ?
            """,
            (plan.safe_query, limit),
        ).fetchall()
    except sqlite3.OperationalError as exc:
        raise ValueError("Search query could not be parsed safely.") from exc

    return plan, [
        SearchHit(
            path=row["path"],
            chunk_index=row["chunk_index"],
            snippet=row["snippet"],
            chat_context=find_chat_search_context(row["text"], plan.terms, plan.phrases),
        )
        for row in rows
    ]
