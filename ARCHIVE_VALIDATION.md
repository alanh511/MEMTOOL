# Archive Validation

Use this guide when you want a quick, repeatable validation pass against a larger mixed archive instead of a one-file proof.

## Purpose

This workflow is meant to answer:

- did ingest finish cleanly on a larger folder?
- did memtool recognize the archive shape honestly?
- do doctor and verify agree with the resulting state?
- are grouped search results still readable across many files?

It does not add a new archive schema or special archive mode inside the database.
It is just an operator workflow built on the existing commands.

## Good Archive Candidates

This workflow is most useful when the target folder contains a mix of:

- markdown or text chat transcripts
- JSON or CSV message exports
- ordinary text PDFs when you want to validate the shipped Path A PDF lane
- generic notes or documents
- enough files that per-file output alone stops being the whole story

## Recommended Validation Flow

### 1. Pick a representative folder

Choose a folder with:

- at least a few chat-shaped files
- at least one generic text file
- enough total files to trigger the larger-archive summaries

### 2. Run the archive smoke script

```powershell
.\scripts\operator_smoke.ps1 `
  -TargetFolder C:\tmp\chat-archive `
  -SearchQuery banana `
  -ExtraSearchQueries rocket,project `
  -ArchiveMode
```

If you also want to validate the shipped PDF lane and compare one PDF against the optional structured challenger:

```powershell
.\scripts\operator_smoke.ps1 `
  -TargetFolder C:\tmp\mixed-archive `
  -SearchQuery banana `
  -ExtraSearchQueries rocket,project `
  -InspectTarget C:\tmp\mixed-archive\manual.pdf `
  -ArchiveMode `
  -PdfMode `
  -PdfCompareTarget C:\tmp\mixed-archive\manual.pdf
```

### 3. What to look for

`ingest`

- format counts look believable
- chat-like versus generic counts look believable
- average chunk and rendered-character summaries look plausible

`doctor`

- archive scale matches the folder size
- format breakdown matches what you expect in the folder
- trigger health is still healthy

`search`

- grouped file output stays readable
- directory summary appears when the result set is broad enough
- chat-shaped files show `Chat Context:` only when the match shape is clear

`inspect`

- the chosen file or folder shows truthful chunk/searchability details
- chat diagnostics stay conservative
- for PDFs, `PDF Outcome:`, `PDF Path:`, and `PDF Route:` stay believable for the chosen file
- for harder PDFs, fallback details should say clearly whether Path C or Path D actually ran or could not be used

`verify`

- integrity stays healthy after ingest

`pdf-compare`

- ordinary `pypdf` output stays separate from the optional `pymupdf4llm` challenger
- the recommendation does not silently promote the challenger into default ingest

## Recommended Queries

Use a few query styles:

- one obvious shared term
- one phrase query
- one chat-specific term such as a speaker name, role, or timestamp fragment

Examples:

- `banana`
- `"project notes"`
- `assistant`

## Choosing an Inspect Target

If you do not pass `-InspectTarget`, the smoke script inspects the target folder.

For more focused validation, point it at:

- one clearly chat-shaped file
- or one file you know should be generic
- or one ordinary PDF that should stay on Path A
- or one harder PDF that should escalate into Path B or Path C

That helps confirm both sides of the archive mix.

## What This Workflow Does Not Promise

- no semantic search
- no conversation splitting into separate stored documents
- no claim that every PDF will succeed through every routed engine on the current machine
- no cloud or background processing

This is still the same local SQLite + exact-search tool, now with routed PDF escalation through Path B/Path C/Path D plus an optional PDF comparison step for operator review.
