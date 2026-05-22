---
description: Sample notes within a domain, identify contradictions and knowledge gaps, save findings to SQLite and notes/.
---

# /audit <domain>

Audit the Second Brain's notes within a domain for contradictions, open questions, and knowledge gaps. This command is Claude-powered — retrieval is local, reasoning is done by you (the model).

## Preconditions

- `data/index.db` must exist and be non-empty.
- Confirm with the user before running on large scopes (>20 notes) — this is token-heavy.

## Step-by-step

### 1. Load notes for the domain

Query SQLite for all notes in the domain:

```bash
python scripts/search.py "" -k 50 --mode fts
```

Or read directly: query `SELECT id, title, filepath, tags_json, concepts_json FROM notes WHERE domain = '<domain>'` via a quick Python one-liner, or use the `/api/notes?domain=<domain>` endpoint.

Actually: read `data/index.db` via Read tool is not possible — instead, use the backend API if running, or list `notes/` via Glob and filter by domain from frontmatter.

**Practical approach:**
1. Glob `notes/*.md`
2. Read each file's frontmatter to check `domain`
3. Collect all notes matching the requested domain
4. Read their full bodies (cap at 12 notes to stay within context budget — sample if more)

### 2. Reason about contradictions and gaps

With all note bodies loaded, perform the following analysis:

**Contradiction detection:** Look for notes that make opposing claims about the same topic. Examples:
- One note says "buy X", another says "sell X"
- One note rates something highly, another rates it poorly
- Different quantitative claims about the same metric

**Gap detection:** Look for:
- Open questions explicitly listed in notes (## Open Questions sections)
- Topics mentioned but never elaborated
- Referenced concepts that don't have their own notes
- Time-sensitive claims that may now be stale (dates mentioned in past tense)

**Tension detection:** Softer than contradiction — notes that pull in different directions without directly contradicting:
- Different frameworks for the same decision
- Partial overlaps in recommendations

### 3. Write findings

For each finding identified, create a structured entry:

**kind** values: `contradiction`, `gap`, `tension`, `stale`

For each finding, prepare:
```
kind: <contradiction|gap|tension|stale>
content: <1-3 sentence description of the finding, specific and actionable>
related_notes: [<note_id>, ...]
```

### 4. Save findings to SQLite

Insert each finding into the `findings` table:

```python
import sqlite3, json
from datetime import datetime, timezone
conn = sqlite3.connect('data/index.db')
conn.execute(
    "INSERT INTO findings (kind, content, related_notes_json, status, created_at) VALUES (?,?,?,?,?)",
    (kind, content, json.dumps(related_note_ids), 'open', datetime.now(timezone.utc).isoformat())
)
conn.commit()
conn.close()
```

Run this for each finding via the Write tool: write a temp script `scripts/_audit_insert.py`, tell the user to run it, then delete it.

### 5. Write a finding note (optional, for significant findings)

If there are 3+ findings or a significant contradiction, write a `type: finding` note to `notes/`:

```yaml
---
id: YYYY-MM-DD-audit-<domain>
title: Audit findings — <domain> (<date>)
source:
  type: original
  url: null
  ingested_at: <ISO timestamp>
type: finding
domain: <domain>
tags: [audit, <domain>]
key_concepts: [audit findings]
revision_history:
  - YYYY-MM-DD: created by /audit
---
```

Body: list all findings with kind, description, and related note links.

Tell the user to run `python scripts/index_note.py notes/<id>.md` to index it.

### 6. Report to user

Print a summary:
- N findings total (X contradictions, Y gaps, Z tensions, W stale)
- List each finding with kind, one-line description, and related note titles
- Next steps: resolve contradictions manually, fill gaps via new ingestion

## Quota discipline

- Note loading uses Read tool — no Claude API calls.
- Only the reasoning step (this) uses Claude tokens.
- Cap at 12 notes per audit run. If domain has more, tell the user and sample the most recent.
- Do NOT re-audit a domain without user confirmation if findings already exist for it.
