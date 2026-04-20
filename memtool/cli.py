from __future__ import annotations

import typer

from memtool.commands.doctor_cmd import doctor_command
from memtool.commands.ingest_cmd import ingest_command
from memtool.commands.inspect_cmd import inspect_command
from memtool.commands.init_cmd import init_command
from memtool.commands.pdf_compare_cmd import pdf_compare_command
from memtool.commands.repair_cmd import repair_command
from memtool.commands.reindex_cmd import reindex_command
from memtool.commands.reset_cmd import reset_command
from memtool.commands.search_cmd import search_command
from memtool.commands.status_cmd import status_command
from memtool.commands.verify_cmd import verify_command

app = typer.Typer(help="A boring, local-first memory tool.")

app.command("init", help="Initialize local memtool state.")(init_command)
app.command("ingest", help="Index supported files from a directory.")(ingest_command)
app.command("status", help="Show current document, chunk, and error counts.")(status_command)
app.command("search", help="Run exact search against indexed chunks.")(search_command)
app.command("inspect", help="Inspect indexed state for a file or directory.")(inspect_command)
app.command("pdf-compare", help="Compare the ordinary PDF path against the optional pymupdf4llm challenger.")(pdf_compare_command)
app.command("doctor", help="Show resolved local state wiring and schema health.")(doctor_command)
app.command("verify", help="Check documents, chunks, and FTS state for integrity mismatches.")(verify_command)
app.command("repair", help="Repair restorable index mismatches and rebuild derived FTS state.")(repair_command)
app.command("reindex", help="Force a rebuild for one file or a directory.")(reindex_command)
app.command("reset", help="Clear indexed state after explicit confirmation.")(reset_command)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
