# MEMTOOL v0.2 Working Notes

This file is a working milestone note for the current `v0.2` branch line. It is not a release note and it is not a promise that every item here will ship unchanged.

The purpose of this file is to make the current checkpoint chain easier to understand and to give future work a clear base.

For the higher-level pre-release summary, see [V0_2_RELEASE_NOTES.md](/C:/Users/alanh/MEMTOOL/V0_2_RELEASE_NOTES.md).

## Current Best Base

For future `v0.2` chat/archive work, the current best base is:

- `v0.2-chat-archive-operator-foundation`

That tag includes the current chat-import, operator-reporting, archive-validation, and conversion-helper work.

## Current v0.2 Checkpoint Chain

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

Separate experimental branch checkpoint:

- `v0.2-pdf-feasibility-round2`

That original PDF checkpoint was useful as the starting experiment. The current repo has now shipped a narrow ordinary-PDF Path A lane in the main codebase, but the broader structured/fallback PDF work should still be treated as separate from the main chat/archive line.

## What The Current v0.2 Chat/Archive Line Includes

- explicit ingest limits and truthful limit reporting
- chat-shaped JSON and CSV normalization into transcript-style searchable lines
- conservative conversation-boundary diagnostics in `inspect`
- mixed-archive ingest reporting for chat-like versus generic files
- chat-aware search context for transcript-style hits
- grouped search result presentation by file
- explainable exact-search ordering:
  - phrase hits first
  - then term density
  - then SQLite `bm25` as a tie-breaker
- clearer search explanation wording for match rules, ordering, and grouped result context
- operator guidance for preparing chat imports
- a small helper script for wrapping pasted transcripts into markdown
- archive-level validation and smoke workflow guidance
- small local conversion helpers for transcript normalization and explicit multi-block splitting

## What This Line Does Not Include Yet

- complex/scientific/multi-column PDF support as a default ingest claim
- heavyweight PDF fallback tools in default ingest
- OCR
- embeddings
- semantic search
- UI or web surfaces
- cloud behavior
- a dedicated app-level chat schema
- splitting one stored file into multiple stored conversation documents

## Best Next Directions

Reasonable next bounded passes from the current base:

- milestone shaping and release notes polish for the `v0.2` line
- cautious operator/docs polish only if a concrete friction point appears
- release-prep shaping if the current operator line is treated as a broader pre-release foundation

Less urgent and higher-risk directions:

- structured/fallback PDF work beyond the current ordinary Path A lane
- anything that adds a new storage model or semantic ranking system

## Working Rule

Treat this line as:

- local-first
- inspectable
- exact-search-first
- conservative about chat structure
- checkpoint-driven

If future work weakens those properties, it should not be treated as a small polish pass.
