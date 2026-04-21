# MEMTOOL Roadmap

This file freezes the intended meaning of `v0.1.0` and gives future branches a narrow planning baseline.

## v0.1.0 Includes

- local SQLite state as the system of record
- trigger-backed FTS5 exact search
- stable user-scoped app state paths
- deterministic chunking
- truthful operator commands:
  - `init`
  - `ingest`
  - `status`
  - `search`
  - `inspect`
  - `doctor`
  - `verify`
  - `repair`
  - `reindex`
  - `reset`
- supported input types:
  - `.txt`
  - `.md`
  - `.json`
  - `.csv`
  - `.pdf` via the ordinary Path A `pypdf` lane
- truthful ordinary-PDF diagnostics and routing hints
- real routed Path B ingest through `pymupdf4llm`
- real routed Path C fallback through `marker` when available
- real routed Path D fallback through `unstructured` when available
- separate `memtool pdf-compare` challenger lane for `pymupdf4llm`
- Windows-aware text decoding with `utf-8-sig`, `utf-8`, then `cp1252`

## Intentionally Excluded From v0.1.0

- complex/scientific/multi-column PDF support beyond the narrow ordinary Path A lane
- heavyweight PDF parsing as the ordinary default path for all PDFs
- embeddings
- semantic search
- UI or web surfaces
- tagging systems
- cloud behavior
- background daemons
- multi-user or service mode

## v0.2.0 Candidate Directions

These are candidate branches, not promises:

- search ranking and snippet tuning
- import limits and large-folder behavior beyond the current v0.1 safety caps
- chat-export normalization and operator prep guidance within existing `.txt`, `.md`, `.json`, and `.csv` support
- conservative conversation-boundary diagnostics for chat-shaped imports
- directory-level ingest reporting for mixed chat archives
- search-result quality improvements for chat-shaped files
- grouped search result presentation for mixed chat archives
- operator conversion guidance and light sample export helpers for chat imports
- search ordering and ranking polish for mixed chat archives
- larger mixed-archive operator summaries for ingest, doctor, and search
- archive-level validation and smoke workflows for larger mixed chat archives
- conversion-helper expansion for messy chat exports within the existing text formats
- deeper PDF routing and structured-document evaluation beyond the current shipped ordinary-PDF lane
- better operator reporting polish based on real manual validation

Current working summary:

- see [V0_2_WORKING_NOTES.md](/C:/Users/alanh/MEMTOOL/V0_2_WORKING_NOTES.md) for the current checkpoint chain and best base tag for future `v0.2` chat/archive work
- see [V0_2_RELEASE_NOTES.md](/C:/Users/alanh/MEMTOOL/V0_2_RELEASE_NOTES.md) for the higher-level pre-release shape of the current `v0.2` operator line

## Branching Guidance

Recommended pattern:

1. tag a known-good checkpoint
2. open one bounded branch
3. run tests and operator smoke checks
4. merge or retag only after the branch earns trust

## Known-Good Validation Path

Use [scripts/operator_smoke.ps1](/C:/Users/alanh/MEMTOOL/scripts/operator_smoke.ps1) for a quick local sanity pass on future branches.
