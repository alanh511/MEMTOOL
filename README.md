# memtool

A boring, local-first, Windows-friendly memory tool.

`memtool` is designed to do a few things reliably:

- ingest local files
- detect changed vs unchanged files
- chunk text deterministically
- index exact text search with SQLite FTS5
- show truthful status
- return visible, explainable matches

## What memtool is

`memtool` is a local document indexing utility for small, inspectable exact-search workflows. It stores its state in a normal SQLite database, keeps file processing deterministic, and favors truthful terminal output over hidden automation.

## What memtool is not

- not a chatbot product
- not a cloud sync service
- not a semantic search tool in v0.1
- not a background daemon
- not a PDF-first ingestion pipeline

## Design goals

- local first
- inspectable state
- deterministic indexing
- no silent skipping
- no hidden global state
- exact search before semantic search
- easy reset
- Windows as a first-class target

## State location

By default, memtool stores app state in `%LOCALAPPDATA%\memtool` on Windows and `~/.memtool` elsewhere.

- `MEMTOOL_HOME` overrides the app directory
- `MEMTOOL_DB` is filename-only and changes the SQLite filename inside that app directory

## Supported file types in v0.1

- `.txt`

Text decoding for `.txt` tries `utf-8`, `utf-8-sig`, then `cp1252`.

Planned next:

- `.md`
- `.json`
- `.csv`

## Install

### 1. Create a virtual environment

```bash
python -m venv .venv
```

### 2. Activate it

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
source .venv/bin/activate
```

### 3. Install the package

```bash
pip install -e .
```

## Quickstart

### 1. Initialize memtool

```bash
memtool init
```

### 2. Create a test file

Create `C:\tmp\memtest\test.txt` with this content:

```text
banana rocket zebra
```

### 3. Ingest the folder

```bash
memtool ingest C:\tmp\memtest
```

### 4. Check status

```bash
memtool status
```

### 5. Search

```bash
memtool search banana
```

Expected result:

- 1 indexed document
- at least 1 chunk
- 1 visible search hit with snippet

## Commands

`init`

Initialize local memtool state.

```bash
memtool init
```

`ingest`

Index files from a folder.

```bash
memtool ingest C:\path\to\folder
```

`status`

Show current database and index status.

```bash
memtool status
```

Shows a small state summary with document, chunk, and error counts.

`search`

Run exact search.

```bash
memtool search banana
```

Shows matching paths, chunk numbers, snippets, and a final hit summary.

`inspect`

Inspect indexed state for a file or directory.

```bash
memtool inspect C:\path\to\file.txt
memtool inspect C:\path\to\folder
```

Shows stored path, status, hash, indexed time, chunk previews, searchable state, and a final document summary.

`doctor`

Show resolved local state wiring and schema health.

```bash
memtool doctor
```

Shows resolved state paths, initialization status, FTS trigger presence, counts, and a final summary line.

`reindex`

Force a rebuild for one file or a directory.

```bash
memtool reindex C:\path\to\file.txt
memtool reindex C:\path\to\folder
```

Shows per-file rebuild actions and a final summary line.

`reset`

Clear indexed state.

```bash
memtool reset --yes
```

## One-file proof

This proof should always pass before adding new features:

1. `memtool init`
2. `memtool ingest <folder-with-one-txt-file>`
3. `memtool status`
4. `memtool search <word-from-file>`

## Rules

- A skipped file must say why.
- If status says indexed, search must be able to find it.
- Exact search must work before semantic search is added.
- The one-file proof must always pass.
- Reset must truly reset.
- Inspect and doctor output should stay truthful and explainable.

## Development

Run tests:

```bash
pytest
```

## Roadmap

### v0.1

- init
- txt ingest
- deterministic chunking
- SQLite metadata
- FTS5 exact search
- status
- reset

### v0.2

- markdown/json/csv
- hash-based reindex improvements
- better snippets
- error reporting polish

### v0.3

- optional local embeddings
- semantic search
- merged ranking
