from __future__ import annotations

import typer

from memtool.commands.doctor_cmd import doctor_command
from memtool.commands.ingest_cmd import ingest_command
from memtool.commands.inspect_cmd import inspect_command
from memtool.commands.init_cmd import init_command
from memtool.commands.reindex_cmd import reindex_command
from memtool.commands.reset_cmd import reset_command
from memtool.commands.search_cmd import search_command
from memtool.commands.status_cmd import status_command

app = typer.Typer(help="A boring, local-first memory tool.")

app.command("init")(init_command)
app.command("ingest")(ingest_command)
app.command("status")(status_command)
app.command("search")(search_command)
app.command("inspect")(inspect_command)
app.command("doctor")(doctor_command)
app.command("reindex")(reindex_command)
app.command("reset")(reset_command)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
