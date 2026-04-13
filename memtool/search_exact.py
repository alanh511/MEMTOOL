from __future__ import annotations

from dataclasses import dataclass
import re
import sqlite3

from memtool.chat_diagnostics import find_chat_search_context
from memtool.models import SearchHit, SearchPlan


TOKEN_PATTERN = re.compile(r"\w+", flags=re.UNICODE)
PHRASE_PATTERN = re.compile(r'"([^"\r\n]+)"')


@dataclass(slots=True)
class _RankedRow:
    path: str
    chunk_index: int
    text: str
    snippet: str
    bm25_score: float
    phrase_hits: int
    unique_term_hits: int
    term_hits: int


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


def _count_occurrences(text: str, needle: str) -> int:
    if not needle:
        return 0
    return text.count(needle)


def _rank_row(text: str, plan: SearchPlan, bm25_score: float) -> tuple[int, int, int, float]:
    lowered = text.lower()
    phrase_hits = sum(_count_occurrences(lowered, phrase.lower()) for phrase in plan.phrases)
    unique_term_hits = sum(1 for term in plan.terms if term.lower() in lowered)
    term_hits = sum(_count_occurrences(lowered, term.lower()) for term in plan.terms)
    return (phrase_hits, unique_term_hits, term_hits, bm25_score)


def search_exact(
    conn: sqlite3.Connection,
    query: str,
    limit: int = 10,
) -> tuple[SearchPlan, list[SearchHit]]:
    plan = build_search_plan(query)

    try:
        rows = conn.execute(
            """
            SELECT d.path, c.chunk_index, c.text,
                   bm25(chunk_fts) AS bm25_score,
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

    ranked_rows = []
    for row in rows:
        phrase_hits, unique_term_hits, term_hits, bm25_score = _rank_row(
            row["text"],
            plan,
            row["bm25_score"],
        )
        ranked_rows.append(
            _RankedRow(
                path=row["path"],
                chunk_index=row["chunk_index"],
                text=row["text"],
                snippet=row["snippet"],
                bm25_score=bm25_score,
                phrase_hits=phrase_hits,
                unique_term_hits=unique_term_hits,
                term_hits=term_hits,
            )
        )

    ranked_rows.sort(
        key=lambda row: (
            -row.phrase_hits,
            -row.unique_term_hits,
            -row.term_hits,
            row.bm25_score,
            row.path,
            row.chunk_index,
        )
    )

    return plan, [
        SearchHit(
            path=row.path,
            chunk_index=row.chunk_index,
            snippet=row.snippet,
            chat_context=find_chat_search_context(row.text, plan.terms, plan.phrases),
        )
        for row in ranked_rows
    ]
