from __future__ import annotations

import sqlite3


def hard_reset(conn: sqlite3.Connection) -> None:
    conn.execute("DELETE FROM chunks;")
    conn.execute("DELETE FROM documents;")
    conn.execute("DELETE FROM errors;")
    conn.execute("DELETE FROM ingest_runs;")
    conn.commit()
