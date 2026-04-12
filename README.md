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

## Architecture And Trust Rules

These rules are part of the v0.1 foundation and are not optional behavior.

### Stable app state

- `get_app_dir()` resolves to an absolute, stable path
- the default app home is user-scoped, not cwd-relative
- `MEMTOOL_HOME` controls app directory location
- `MEMTOOL_DB` controls the SQLite filename inside that app directory
- operator commands should keep pointing at the same state unless the user explicitly changes the environment

### SQLite is the system of record

- SQLite is the canonical stored state for documents, chunks, ingest runs, and errors
- command output must reflect the actual database state
- memtool should fail clearly rather than invent or imply missing state

### Chunks are the FTS source of truth

- `chunks` is the content source of truth
- `chunk_fts` is derived search state
- SQLite triggers keep FTS rows synchronized with chunk inserts, updates, and deletes
- emptied or rewritten files must not leave stale searchable rows behind

### Exact search is the primary retrieval mode

- exact search comes before any semantic or embedding behavior
- the default search path should stay simple, visible, and explainable
- ordinary user input should fail clearly or be handled safely, not expose raw parser surprises

### Operator visibility is non-negotiable

- `status`, `inspect`, `doctor`, `search`, and `reindex` should expose truthful state
- skipped, updated, failed, and empty-result cases must be visible
- missing initialization should produce a direct message such as running `memtool init`
- boring correctness is more important than clever output

## Supported file types in v0.1

- `.txt`
- `.md`
- `.json`
- `.csv`

Text decoding for text-based inputs tries `utf-8`, `utf-8-sig`, then `cp1252`.

Format behavior:

- markdown stays readable and searchable as text
- json is flattened into simple `path: value` lines
- csv is rendered as predictable searchable rows

CSV notes:

- quoted commas and embedded newlines are normalized into searchable row text
- blank rows are skipped
- if the first row is not a clean unique header row, memtool uses generated column names such as `col1`, `col2`

## Text Rendering Rules

These rendering rules are part of the regression surface for the current text-format support.

### Markdown rendering

- markdown is stored as readable source text rather than converted to HTML
- headings, list items, links, and fenced code blocks stay searchable as plain text
- empty markdown files ingest cleanly and should not produce false hits

### JSON flattening

- JSON is flattened into one searchable line per leaf value
- object paths use dot notation such as `book.title`
- array items use index notation such as `chapters[0].name`
- booleans render as `true` or `false`
- null renders as `null`

### CSV row rendering

- CSV renders into searchable row lines with predictable `name=value` pairs
- clean unique header rows are preserved and emitted as `columns: ...`
- missing or duplicate headers fall back to generated names such as `col1`, `col2`
- quoted commas and embedded newlines are normalized into single-line searchable cells
- blank rows are skipped and rendered row numbers stay contiguous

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

You can also ingest these file types in the same folder:

- `notes.md`
- `book.json`
- `chapters.csv`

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

Supported v0.1 input types: `.txt`, `.md`, `.json`, `.csv`

`status`

Show current database and index status.

```bash
memtool status
```

Shows a small state summary with document, chunk, and error counts.
If memtool has not been initialized yet, it tells you to run `memtool init`.

`search`

Run exact search.

```bash
memtool search banana
```

Shows matching paths, chunk numbers, snippets, and a final hit summary.
For empty results it reports `Results: 0 hits.`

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

If memtool has not been initialized yet, it tells you to run `memtool init`.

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
- txt/md/json/csv ingest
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
