from __future__ import annotations

import importlib.resources as resources
import sqlite3

from memtool.db import init_schema
from memtool.models import RepairReport
from memtool.verify import get_verify_report


def repair_index_state(conn: sqlite3.Connection) -> RepairReport:
    before = get_verify_report(conn)
    restored_triggers = list(before["missing_triggers"])
    rebuilt_fts = False

    if restored_triggers:
        schema_sql = resources.files("memtool").joinpath("schema.sql").read_text(encoding="utf-8")
        init_schema(conn, schema_sql)

    if (
        restored_triggers
        or before["missing_fts_rows"]
        or before["orphaned_fts_rows"]
        or before["chunks"] != before["fts_rows"]
        or not before["fts_integrity_ok"]
    ):
        conn.execute("INSERT INTO chunk_fts(chunk_fts) VALUES ('rebuild')")
        conn.commit()
        rebuilt_fts = True

    after = get_verify_report(conn)

    return RepairReport(
        before_healthy=bool(before["healthy"]),
        after_healthy=bool(after["healthy"]),
        restored_triggers=restored_triggers,
        rebuilt_fts=rebuilt_fts,
        before_missing_document_rows=int(before["missing_document_rows"]),
        before_missing_fts_rows=int(before["missing_fts_rows"]),
        before_orphaned_fts_rows=int(before["orphaned_fts_rows"]),
        after_missing_document_rows=int(after["missing_document_rows"]),
        after_missing_fts_rows=int(after["missing_fts_rows"]),
        after_orphaned_fts_rows=int(after["orphaned_fts_rows"]),
        before_fts_rows=int(before["fts_rows"]),
        after_fts_rows=int(after["fts_rows"]),
        remaining_guidance=list(after["guidance"]),
    )
