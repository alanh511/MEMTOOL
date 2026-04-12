from __future__ import annotations

import sqlite3

from memtool.db import is_initialized
from memtool.paths import get_app_dir, get_db_path, get_log_path
from memtool.status import get_status


REQUIRED_FTS_TRIGGERS = ("chunks_ai", "chunks_ad", "chunks_au")


def get_doctor_report() -> dict[str, object]:
    app_dir = get_app_dir()
    db_path = get_db_path()
    log_path = get_log_path()

    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        initialized = is_initialized(conn)
        trigger_rows = conn.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'trigger'
            """
        ).fetchall()
        trigger_names = {row["name"] for row in trigger_rows}
        trigger_status = {
            name: (name in trigger_names)
            for name in REQUIRED_FTS_TRIGGERS
        }

        counts = get_status(conn) if initialized else {"documents": 0, "chunks": 0, "errors": 0}
    finally:
        conn.close()

    return {
        "app_dir": str(app_dir),
        "db_path": str(db_path),
        "log_path": str(log_path),
        "initialized": initialized,
        "fts_triggers": trigger_status,
        "counts": counts,
    }
