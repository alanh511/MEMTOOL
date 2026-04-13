# Chat Conversion Helpers

Use these helpers when the export is close to useful, but still messy enough that you want one cleanup step before ingest.

These scripts are intentionally small and conservative.
They do not add a new MEMTOOL schema.
They just help you produce cleaner `.md` or `.txt` inputs that fit the existing import rules.

## Quick Picker

Use the smallest helper that matches the problem:

- already readable, just needs a heading: `prepare_chat_transcript.ps1`
- readable but separator styles are inconsistent: `normalize_chat_transcript.ps1`
- one file clearly contains several conversations separated by divider lines: `split_chat_blocks.ps1`

If the export is already a clean `.json` message array or `.csv` message table, do not run these helpers first. Ingest it directly.

## Before You Touch The File

Check these first:

- can you already read the conversation as plain text?
- are timestamps and speaker roles visible?
- does the file really contain more than one conversation, or just one long one?
- are there screenshots, attachments, or proprietary blobs mixed into the export?

If the answer to the last question is yes, clean those out before using these helpers.

## 1. Wrap A Plain Transcript

If you already have a readable transcript and just want a MEMTOOL-ready markdown wrapper:

```powershell
.\scripts\prepare_chat_transcript.ps1 `
  -InputPath C:\tmp\raw_chat.txt `
  -OutputPath C:\tmp\chat_export.md `
  -Title "Project Notes"
```

Best for:

- pasted conversations that are already readable
- simple exports that only need a heading and optional date line

Example result:

```md
# Chat Export: Project Notes

[2026-04-13 09:10] User:
How do I attach the older data to memtool?
```

## 2. Normalize Messy Speaker / Timestamp Lines

If the transcript has inconsistent separators such as:

```text
2026-04-13 09:10 - user - How do I attach the older data?
Assistant (2026-04-13 09:11) - Point memtool at the old state folder.
```

Use:

```powershell
.\scripts\normalize_chat_transcript.ps1 `
  -InputPath C:\tmp\messy_chat.txt `
  -OutputPath C:\tmp\normalized_chat.md `
  -Title "Normalized Project Notes"
```

That helper rewrites only a few obvious patterns into a cleaner transcript shape such as:

```text
[2026-04-13 09:10] User:
How do I attach the older data?

[2026-04-13 09:11] Assistant:
Point memtool at the old state folder.
```

Best for:

- obvious timestamp/role separator cleanup
- transcripts that are readable but inconsistent

Not for:

- heavily malformed exports
- screenshots or image-only captures
- binary attachments

Safer rule:

- use this when the lines are already understandable to a person
- do not use it as a rescue tool for deeply broken exports

## 3. Split Explicit Multi-Block Exports

If one big text export contains obvious conversation blocks separated by divider lines, split it before ingest:

```powershell
.\scripts\split_chat_blocks.ps1 `
  -InputPath C:\tmp\combined_chat.txt `
  -OutputDirectory C:\tmp\split_chat `
  -BaseName chat `
  -TitlePrefix "Project Chat"
```

By default, the script splits on obvious divider lines such as `---` or `====`.
Each block becomes its own file.

Best for:

- exports where several conversations were glued together
- archives where you want one conversation per file on purpose

Check the output after splitting:

- make sure each file really reads like one conversation
- make sure divider lines were actual conversation separators, not just formatting noise
- keep or rename only the files you want to ingest

If your export uses a different divider, pass a custom regex:

```powershell
.\scripts\split_chat_blocks.ps1 `
  -InputPath C:\tmp\combined_chat.txt `
  -OutputDirectory C:\tmp\split_chat `
  -SeparatorPattern '^Conversation \d+$'
```

## Recommended Workflow

1. Start with the most boring helper that solves the problem.
2. Keep one conversation per file when that is practical.
3. Spot-check the cleaned output in a text editor.
4. Ingest the cleaned folder.
5. Run:

```powershell
memtool doctor
memtool search banana
memtool inspect C:\path\to\one\file.md
memtool verify
```

## Common Mistakes

- wrapping a file that actually needs splitting first
- splitting on decorative divider lines that are not real conversation boundaries
- normalizing away timestamps or role labels you wanted to keep searchable
- converting a good JSON or CSV export into plain text for no reason

## What To Avoid

- trying to rescue proprietary app databases directly
- mixing screenshots or attachments into text
- over-cleaning until timestamps, roles, or boundaries disappear
- splitting on ambiguous patterns unless you have checked the output
