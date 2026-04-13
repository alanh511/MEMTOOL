# Chat Conversion Helpers

Use these helpers when the export is close to useful, but still messy enough that you want one cleanup step before ingest.

These scripts are intentionally small and conservative.
They do not add a new MEMTOOL schema.
They just help you produce cleaner `.md` or `.txt` inputs that fit the existing import rules.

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
3. Ingest the cleaned folder.
4. Run:

```powershell
memtool doctor
memtool search banana
memtool inspect C:\path\to\one\file.md
memtool verify
```

## What To Avoid

- trying to rescue proprietary app databases directly
- mixing screenshots or attachments into text
- over-cleaning until timestamps, roles, or boundaries disappear
- splitting on ambiguous patterns unless you have checked the output
