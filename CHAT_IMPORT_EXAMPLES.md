# Chat Import Examples

This file shows practical, MEMTOOL-friendly chat export shapes using the formats the tool already supports.

General rules:

- keep one conversation or thread per file when possible
- preserve speaker names or roles
- preserve timestamps when they are available
- keep attachments out of the text body, or replace them with short text placeholders
- prefer readable exported text over proprietary app databases

Quick rule of thumb:

- if it is already readable, keep it simple
- if it is messy but still plain text, use a helper
- if it is already clean JSON or CSV, preserve that structure

## Good `.md` Shape

Use markdown when you want a readable transcript that still looks natural in a text editor.

```md
# Chat Export: Project Notes

[2026-04-13 09:10] User:
How do I attach the older data to memtool?

[2026-04-13 09:11] Assistant:
Point memtool at the old state folder or old memtool.db.
```

Best for:

- pasted conversations
- manually cleaned exports
- transcripts you want to read and search directly

## Good `.txt` Shape

Use plain text when markdown structure is unnecessary.

```text
[2026-04-13 09:10] User:
How do I attach the older data to memtool?

[2026-04-13 09:11] Assistant:
Point memtool at the old state folder or old memtool.db.
```

Best for:

- quick transcript dumps
- copy/paste exports from chat tools
- simple local notes with speaker lines

## Good `.json` Shape

Use JSON when the export already has clear message records.

```json
[
  {
    "timestamp": "2026-04-13T09:10:00",
    "role": "user",
    "content": "How do I attach the older data to memtool?"
  },
  {
    "timestamp": "2026-04-13T09:11:00",
    "role": "assistant",
    "content": "Point memtool at the old state folder or old memtool.db."
  }
]
```

Best for:

- exported API/chat logs
- archives that already have message objects
- keeping timestamps and roles explicit

## Good `.csv` Shape

Use CSV when each row is naturally one message.

```csv
timestamp,role,content
2026-04-13 09:10,user,How do I attach the older data to memtool?
2026-04-13 09:11,assistant,Point memtool at the old state folder or old memtool.db.
```

Best for:

- spreadsheet exports
- row-based archives
- bulk cleanup in Excel or LibreOffice before ingest

## What To Avoid

- proprietary app database files
- screenshots or image-only chat captures
- mixed binary attachments inside text exports
- many unrelated conversations jammed into one file unless you want one document with multiple conversation blocks

## Helper Script

If you have a pasted transcript and want a quick MEMTOOL-ready markdown wrapper, use:

```powershell
.\scripts\prepare_chat_transcript.ps1 `
  -InputPath C:\tmp\raw_chat.txt `
  -OutputPath C:\tmp\chat_export.md `
  -Title "Project Notes"
```

That helper does not invent structure. It simply wraps a plain transcript in a consistent, readable markdown shell so it is easier to ingest and inspect.

For messier exports, see [CHAT_CONVERSION_HELPERS.md](/C:/Users/alanh/MEMTOOL/CHAT_CONVERSION_HELPERS.md) for:

- normalizing common timestamp/speaker separator patterns
- splitting explicit multi-block exports into one-conversation-per-file
- choosing the smallest helper that gets the archive into a trustworthy shape

Recommended order:

1. keep the original export untouched
2. make a cleaned copy
3. ingest the cleaned copy
4. use `memtool inspect` and `memtool search` to confirm the result is actually better
