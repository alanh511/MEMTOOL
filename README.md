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
- `.pdf`

Text decoding for text-based inputs tries `utf-8-sig`, `utf-8`, then `cp1252`.

Format behavior:

- markdown stays readable and searchable as text
- json is flattened into simple `path: value` lines
- csv is rendered as predictable searchable rows
- pdf uses the ordinary local `pypdf` path with page-labeled extracted text such as `page 1:`
- chat-like JSON arrays and CSV rows with message fields are rendered into readable transcript-style message lines when that can be done safely

CSV notes:

- quoted commas and embedded newlines are normalized into searchable row text
- blank rows are skipped
- if the first row is not a clean unique header row, memtool uses generated column names such as `col1`, `col2`

## PDF Contract

PDF support is intentionally narrow and explicit.

- default PDF ingest is Path A using `pypdf`
- the shipped claim is ordinary text PDFs, not all PDFs
- extracted PDF text is stored with visible page anchors such as `page 1:`
- `ingest` and `inspect` report truthful PDF outcomes:
  - `ordinary PDF extracted successfully`
  - `PDF extracted minimal text`
  - `likely unsupported/harder PDF`
- `ingest` and `inspect` also report routing hints:
  - `stay on Path A`
  - `flag for Path B review`
  - `flag for Path C only if Path B fails`

Current routing intent:

- Path A: ordinary PDF -> `pypdf`
- Path B: complex / scientific / multi-column PDF -> `pymupdf4llm`
- Path C: giant or failed complex PDF -> `marker` heavy fallback when available
- Path D: giant or failed complex PDF after Path C -> `unstructured` deep fallback when available

Useful routing cues include:

- more than about `100-150` pages
- scientific or reference-heavy text
- table-heavy or figure-heavy text
- repeated header/footer-like lines
- weak or misleading ordinary extraction

Current non-claims:

- complex scientific, multi-column, table-heavy, or scan-like PDFs are not treated as solved by the shipped Path A parser
- `pymupdf4llm` remains the explicit Path B/`pdf-compare` engine rather than the ordinary default path
- `marker` is an escalated Path C fallback, not the ordinary default ingest path
- `unstructured` is an escalated Path D fallback, not the ordinary default ingest path
- if the local heavy PDF stack is unavailable or broken, memtool reports that truthfully and falls back instead of pretending the hard PDF path worked

## Chat Import Guidance

memtool does not have a separate chat database or chat-only schema in v0.2 work. The safe path is still to ingest exported chats through the existing text formats that memtool already supports.

Recommended shapes:

- `.md`: one transcript per file with visible speaker and timestamp lines
- `.txt`: one transcript per file with readable speaker/timestamp markers
- `.json`: arrays of message objects with fields such as `timestamp`, `role`, and `content`
- `.csv`: one message per row with headers such as `timestamp`, `role`, and `content`

Recommended operator preparation:

- keep one conversation or thread per file when possible
- preserve speaker names or roles
- preserve timestamps when available
- export attachments as text placeholders or omit them cleanly rather than mixing in binary blobs
- prefer readable exports over proprietary app databases
- use [CHAT_IMPORT_EXAMPLES.md](/C:/Users/alanh/MEMTOOL/CHAT_IMPORT_EXAMPLES.md) as the quick reference for good `.txt`, `.md`, `.json`, and `.csv` chat shapes
- use [CHAT_CONVERSION_HELPERS.md](/C:/Users/alanh/MEMTOOL/CHAT_CONVERSION_HELPERS.md) when an export is close to useful but still needs a small cleanup step

For chat-like JSON and CSV exports, memtool will render message-shaped records into transcript-style searchable lines such as:

```text
message 1: | timestamp=2026-04-13T09:10:00 | role=user | content=How do I attach the older data?
```

If a JSON or CSV file is not clearly chat-shaped, memtool falls back to the normal generic rendering rules instead of guessing.
Likewise, chat diagnostics in `inspect` stay conservative: if a transcript shape is ambiguous, memtool does not invent conversation boundaries.
At the folder level, `ingest` also summarizes how many files looked chat-like, how many looked like one conversation versus multiple blocks, and how many stayed generic.
For chat-shaped files, `search` now also tries to show a more readable chat context line when the hit clearly maps to a timestamp/role-style transcript line or a normalized `message N: ...` line. If the file is not clearly chat-shaped, search stays on the normal snippet path.
For pasted transcripts, you can also use [scripts/prepare_chat_transcript.ps1](/C:/Users/alanh/MEMTOOL/scripts/prepare_chat_transcript.ps1) to wrap a plain transcript into a consistent markdown export before ingest.
For messier chat dumps, the local helper scripts in [CHAT_CONVERSION_HELPERS.md](/C:/Users/alanh/MEMTOOL/CHAT_CONVERSION_HELPERS.md) cover small cleanup tasks such as normalizing obvious timestamp/speaker separators and splitting explicit multi-block exports into one conversation per file.
The intended flow is: keep the original export, make a cleaned copy only when needed, then validate the result with `memtool inspect`, `memtool search`, and `memtool verify`.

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
- when a top-level JSON array is clearly message-shaped, memtool renders one transcript-style line per message using fields such as `timestamp`, `role`, and `content`

### CSV row rendering

- CSV renders into searchable row lines with predictable `name=value` pairs
- clean unique header rows are preserved and emitted as `columns: ...`
- missing or duplicate headers fall back to generated names such as `col1`, `col2`
- quoted commas and embedded newlines are normalized into single-line searchable cells
- blank rows are skipped and rendered row numbers stay contiguous
- when CSV headers clearly describe chat messages, such as `timestamp`, `role`, and `content`, memtool renders transcript-style `message N: ...` lines while preserving the header line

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

Optional developer install:

```bash
pip install -e ".[dev]"
```

Run the CLI either way:

```bash
memtool --help
python -m memtool --help
```

## Quickstart

### 1. Initialize memtool state

```bash
memtool init
```

### 2. Create a test folder and file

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

### 6. Verify the index state

```bash
memtool verify
```

Expected result:

- 1 indexed document
- at least 1 chunk
- 1 visible search hit with snippet
- `memtool verify` reports healthy integrity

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
Per-file ingest output includes detected format, chunk count, rendered character count, chunking settings, explicit file/render limits, and warnings for unusually large rendered content.
For mixed chat archives, ingest also reports conservative shape hints such as `shape=chat-like/one conversation`, `shape=chat-like/multiple blocks`, or `shape=generic`. When timestamp/role-style message lines are detectable, ingest reports that too. If the file shape is ambiguous, memtool keeps the report generic instead of inventing structure.
For larger mixed archives, ingest also adds a compact archive summary with format counts and average rendered/chunk totals so operators can read the folder as a whole instead of only one file at a time.
Files can be:
- indexed normally
- indexed with truncated rendered content when the render cap is reached
- skipped because they are unchanged
- rejected when file size exceeds the configured limit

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
memtool search "banana rocket"
memtool search "\"rocket zebra\""
```

Shows the original query, how memtool interpreted it, the current match rules, match snippets, and a final hit summary.
Unquoted words are treated as required terms. Quoted text is treated as a required phrase when the quotes are balanced.
For chat-shaped files, search may also show a `Chat Context:` line to make speaker/timestamp context easier to read without changing how the content is stored.
When multiple hits come from the same file, search groups them under one file heading to reduce repeated path noise in mixed archive folders.
When multiple exact matches are returned, search explains the ordering directly: phrase matches first, then term coverage, then term density, then SQLite `bm25` as a tie-breaker.
When a search spans a larger mixed archive, search also adds a compact archive-view summary so operators can see hit distribution across directories before reading the grouped file details.
For empty results it reports `Results: 0 hits.`, gives a short next-step hint, and still exits cleanly.

`inspect`

Inspect indexed state for a file or directory.

```bash
memtool inspect C:\path\to\file.txt
memtool inspect C:\path\to\folder
```

Shows stored path, detected format, render mode, hash, indexed time, rendered character count, chunking settings, chunk previews with char ranges, preview limits, searchable state, and a final `documents=...` summary.
If a file was partially rendered or rejected by limits, `inspect` shows that in `Status` and `Status Note`.
For chat-shaped files, `inspect` also reports conservative diagnostics such as whether the file appears to contain one conversation or multiple conversation blocks, whether timestamp/role-style message lines were detected, and the conversation-block count when that shape is clear enough to report safely.

`doctor`

Show resolved local state wiring and schema health.

```bash
memtool doctor
```

Shows resolved state paths, db/log existence, initialization status, FTS trigger health, chunking settings, preview limits, large-content warning threshold, supported formats, counts, last ingest summary, and a final summary line.
The doctor report also shows the active file-size and rendered-character ingest limits.
For larger or mixed archives, `doctor` also reports a simple archive scale hint and the observed format breakdown from indexed documents.

`verify`

Run an index-integrity check across documents, chunks, and FTS rows.

```bash
memtool verify
```

Shows whether documents, chunks, and FTS rows are consistent, reports mismatches clearly, gives short operator guidance, and exits non-zero when corrective action is still needed.

`repair`

Repair restorable index mismatches and rebuild derived FTS state.

```bash
memtool repair
```

Use this after `memtool verify` reports a mismatch. `repair` restores required FTS triggers from the schema when needed, rebuilds `chunk_fts` from stored `chunks`, shows a before/after integrity report, and exits non-zero if a full reset is still required.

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

## Recommended Operator Flow

For the boring, trustworthy path:

1. `memtool init`
2. `memtool ingest <folder>`
3. `memtool status`
4. `memtool search <query>`
5. `memtool verify`

If `verify` reports a mismatch:

1. `memtool repair`
2. `memtool verify`
3. `memtool reset --yes` only if repair guidance says the stored links are no longer trustworthy

For a repeatable local sanity pass on future branches, run [scripts/operator_smoke.ps1](/C:/Users/alanh/MEMTOOL/scripts/operator_smoke.ps1) against a test folder.
For larger mixed folders, use [ARCHIVE_VALIDATION.md](/C:/Users/alanh/MEMTOOL/ARCHIVE_VALIDATION.md) with the same script in `-ArchiveMode` so ingest, doctor, grouped search output, inspect, and verify are exercised together.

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

Release-candidate sanity check:

```bash
python -m pytest
python -m memtool --help
```

Operator smoke check:

```powershell
.\scripts\operator_smoke.ps1 -TargetFolder C:\tmp\memtest -SearchQuery banana
```

Archive validation check:

```powershell
.\scripts\operator_smoke.ps1 -TargetFolder C:\tmp\chat-archive -SearchQuery banana -ExtraSearchQueries rocket,project -ArchiveMode
```

Chat transcript helper:

```powershell
.\scripts\prepare_chat_transcript.ps1 -InputPath C:\tmp\raw_chat.txt -OutputPath C:\tmp\chat_export.md -Title "Project Notes"
```

Chat conversion helpers:

```powershell
.\scripts\normalize_chat_transcript.ps1 -InputPath C:\tmp\messy_chat.txt -OutputPath C:\tmp\normalized_chat.md -Title "Normalized Project Notes"
.\scripts\split_chat_blocks.ps1 -InputPath C:\tmp\combined_chat.txt -OutputDirectory C:\tmp\split_chat -BaseName chat -TitlePrefix "Project Chat"
```

Planning notes for post-`v0.1.0` work live in [ROADMAP.md](/C:/Users/alanh/MEMTOOL/ROADMAP.md).
The current `v0.2` working milestone summary lives in [V0_2_WORKING_NOTES.md](/C:/Users/alanh/MEMTOOL/V0_2_WORKING_NOTES.md).
The higher-level `v0.2` pre-release shape lives in [V0_2_RELEASE_NOTES.md](/C:/Users/alanh/MEMTOOL/V0_2_RELEASE_NOTES.md).
The larger-folder validation checklist lives in [ARCHIVE_VALIDATION.md](/C:/Users/alanh/MEMTOOL/ARCHIVE_VALIDATION.md).
Chat cleanup helper guidance lives in [CHAT_CONVERSION_HELPERS.md](/C:/Users/alanh/MEMTOOL/CHAT_CONVERSION_HELPERS.md).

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
