from __future__ import annotations

import sqlite3


def get_status(conn: sqlite3.Connection) -> dict[str, int]:
    documents = conn.execute("SELECT COUNT(*) AS count FROM documents").fetchone()["count"]
    chunks = conn.execute("SELECT COUNT(*) AS count FROM chunks").fetchone()["count"]
    errors = conn.execute("SELECT COUNT(*) AS count FROM errors").fetchone()["count"]
    return {
        "documents": documents,
        "chunks": chunks,
        "errors": errors,
    }
