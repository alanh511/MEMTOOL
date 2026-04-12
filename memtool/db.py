from __future__ import annotations

import sqlite3
from pathlib import Path


class MemtoolNotInitializedError(RuntimeError):
    """Raised when memtool state has not been initialized yet."""


REQUIRED_TABLES = {
    "documents",
    "chunks",
    "chunk_fts",
    "ingest_runs",
    "errors",
}


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_schema(conn: sqlite3.Connection, schema_sql: str) -> None:
    conn.executescript(schema_sql)
    conn.commit()


def is_initialized(conn: sqlite3.Connection) -> bool:
    rows = conn.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type IN ('table', 'view')
        """
    ).fetchall()
    table_names = {row["name"] for row in rows}
    return REQUIRED_TABLES.issubset(table_names)


def require_initialized(conn: sqlite3.Connection) -> None:
    if not is_initialized(conn):
        raise MemtoolNotInitializedError(
            "memtool is not initialized; run `memtool init`."
        )
