# MEMTOOL v0.2 Working Release Shape

This file is a release-shaping note for the current `v0.2` operator line.

It is not a final release note and it is not a promise that every checkpoint here will ship unchanged.
Its purpose is to describe the current pre-release foundation clearly enough that future work has one honest base.

## Best Current Base

For future `v0.2` chat/archive work, use:

- `v0.2-chat-archive-operator-foundation`

That tag is the best current umbrella base for the chat/archive operator line.

## What The Main v0.2 Operator Line Includes

- explicit ingest limits and truthful limit reporting
- chat-shaped JSON and CSV normalization into transcript-style searchable lines
- conservative conversation-boundary diagnostics in `inspect`
- mixed-archive ingest reporting for chat-like versus generic files
- chat-aware search context for transcript-style hits
- grouped search result presentation by file
- explainable exact-search ordering and clearer search explanation wording
- operator guidance for preparing chat imports
- archive-scale validation and smoke workflow guidance
- small local conversion helpers for:
  - wrapping pasted transcripts
  - normalizing obvious separator patterns
  - splitting explicit multi-block exports
- narrow ordinary-PDF Path A support using `pypdf`
- truthful PDF outcome reporting and route hints in `ingest` and `inspect`
- optional `memtool pdf-compare` challenger evaluation for `pymupdf4llm`

## What This Line Still Does Not Include

- complex/scientific/multi-column PDF support as a shipped default ingest claim
- heavyweight PDF fallback tools in default ingest
- OCR
- embeddings
- semantic search
- UI or web surfaces
- cloud behavior
- a dedicated app-level chat schema
- splitting one stored file into multiple stored conversation documents automatically

## Current Checkpoint Ladder

Core chat/archive line:

- `v0.2-import-limits-foundation`
- `v0.2-chat-import-normalization`
- `v0.2-conversation-boundary-diagnostics`
- `v0.2-mixed-chat-archive-reporting`
- `v0.2-chat-search-result-quality`
- `v0.2-directory-search-result-grouping`
- `v0.2-chat-import-guidance`
- `v0.2-search-ordering-polish`
- `v0.2-chat-archive-foundation`
- `v0.2-large-archive-operator-pass`
- `v0.2-archive-validation-pass`
- `v0.2-chat-archive-operator-foundation`
- `v0.2-conversion-helper-pass`
- `v0.2-conversion-helper-docs-polish`
- `v0.2-search-explanation-polish`

Separate experiment:

- `v0.2-pdf-feasibility-round2`

That original PDF experiment remains useful as the historical starting point, but the repo now ships a narrow ordinary-PDF Path A lane in the main codebase. The broader structured/fallback PDF story still remains outside the main operator line.

## Repo Shape

The repo now has three distinct lanes:

- stable released lane:
  - `v0.1.0`
  - `v0.1.0-postrelease-docs`
- main forward `v0.2` operator lane:
  - `v0.2-chat-archive-operator-foundation`
  - later bounded passes built on that line
- separate PDF lanes:
  - shipped ordinary Path A in the main repo
  - `v0.2-pdf-feasibility-round2` as the historical experiment base
  - separate challenger/fallback directions beyond the shipped ordinary path

## Most Sensible Next Directions

- pause and treat the current operator line as a strong pre-release foundation
- do only bounded polish passes from the operator foundation tag
- keep deeper structured/fallback PDF work deliberate and separate from default ingest

## Working Rule

Treat the current `v0.2` line as:

- local-first
- inspectable
- exact-search-first
- conservative about chat structure
- operator-readable
- checkpoint-driven
