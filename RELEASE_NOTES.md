# MEMTOOL v0.1.0-rc1

This release candidate captures the v0.1 local-first exact-search foundation.

## Included

- local SQLite state with trigger-backed FTS5 synchronization
- stable user-scoped app state paths
- exact search with readable operator output
- inspect, doctor, verify, repair, and reindex operator workflows
- `.txt`, `.md`, `.json`, and `.csv` input support
- fixture-backed regression coverage for text rendering and trust paths

## Operator workflow

Recommended command flow:

1. `memtool init`
2. `memtool ingest <folder>`
3. `memtool status`
4. `memtool search <query>`
5. `memtool verify`

If integrity mismatches are reported:

1. `memtool repair`
2. `memtool verify`
3. `memtool reset --yes` only when repair guidance says the stored links are no longer trustworthy

## Not in v0.1

- PDF support
- embeddings
- semantic search
- UI
- tagging
- cloud features

## Release check

- package install: `pip install -e .`
- CLI entrypoints: `memtool --help` and `python -m memtool --help`
- test suite: `python -m pytest`
