from __future__ import annotations

import sqlite3

from memtool.config import AppConfig
from memtool.db import is_initialized
from memtool.paths import get_app_dir, get_db_path, get_log_path
from memtool.status import get_status


REQUIRED_FTS_TRIGGERS = ("chunks_ai", "chunks_ad", "chunks_au")


def get_doctor_report() -> dict[str, object]:
    app_dir = get_app_dir()
    db_path = get_db_path()
    log_path = get_log_path()
    config = AppConfig()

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
        trigger_healthy = all(trigger_status.values())

        counts = get_status(conn) if initialized else {"documents": 0, "chunks": 0, "errors": 0}
        format_counts = {}
        if initialized:
            format_rows = conn.execute(
                """
                SELECT
                    CASE
                        WHEN lower(filename) LIKE '%.txt' THEN '.txt'
                        WHEN lower(filename) LIKE '%.md' THEN '.md'
                        WHEN lower(filename) LIKE '%.json' THEN '.json'
                        WHEN lower(filename) LIKE '%.csv' THEN '.csv'
                        WHEN lower(filename) LIKE '%.pdf' THEN '.pdf'
                        ELSE 'other'
                    END AS format_name,
                    COUNT(*) AS count
                FROM documents
                GROUP BY format_name
                ORDER BY format_name
                """
            ).fetchall()
            format_counts = {
                row["format_name"]: row["count"]
                for row in format_rows
            }
        last_run = conn.execute(
            """
            SELECT started_time, finished_time, files_seen, files_indexed, files_updated, files_skipped, files_failed
            FROM ingest_runs
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone() if initialized else None
    finally:
        conn.close()

    return {
        "app_dir": str(app_dir),
        "db_path": str(db_path),
        "log_path": str(log_path),
        "db_exists": db_path.exists(),
        "log_exists": log_path.exists(),
        "initialized": initialized,
        "fts_triggers": trigger_status,
        "trigger_healthy": trigger_healthy,
        "supported_extensions": config.supported_extensions,
        "chunk_size_chars": config.chunk_size_chars,
        "chunk_overlap_chars": config.chunk_overlap_chars,
        "large_content_threshold_chars": config.chunk_size_chars * 4,
        "max_file_size_bytes": config.max_file_size_bytes,
        "max_rendered_chars": config.max_rendered_chars,
        "preview_limit_chunks": 5,
        "preview_char_limit": 80,
        "counts": counts,
        "format_counts": format_counts,
        "archive_scale": (
            "large archive" if counts["documents"] >= 5 else "small archive"
        ),
        "last_ingest_run": dict(last_run) if last_run else None,
    }
