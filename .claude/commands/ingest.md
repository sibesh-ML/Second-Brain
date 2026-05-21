---
description: Process everything in inbox/ into structured markdown notes, SQLite rows, and ChromaDB embeddings.
---

# /ingest

Process every item in `inbox/` (excluding `inbox/archive/`) into the Second Brain. Run this as a single batched session per the quota discipline rules in `CLAUDE.md`.

## Preconditions

- Confirm `data/index.db` exists. If not, tell the user to run `python scripts/db_init.py` first.
- The venv must be active (`sentence-transformers`, `trafilatura`, `pypdf`, `chromadb` installed).

## Step-by-step

### 1. Enumerate inbox

List every file in `inbox/` matching `*.url`, `*.pdf`, `*.txt`, `*.md`. Skip `inbox/archive/` and any dotfiles. If the list is empty, print `Inbox is empty — nothing to ingest.` and exit cleanly (no-op, no commit).

**Two routing paths based on extension:**
- `.url`, `.pdf`, `.txt` → **standard ingest path** (Step 2 below)
- `.md` → **Aggregator promotion path** (Step 2-ALT below)

### 2. Standard ingest path (`.url`, `.pdf`, `.txt`)

Process items **one at a time**. On failure, log and continue.

**2a. Parse**

Pick the parser by extension:
- `.url` or `.txt` → `python scripts/parse_text.py <path>`
- `.pdf` → `python scripts/parse_pdf.py <path>`

The parser prints JSON with `source_type`, `source_url`, `title`, `body`. If it exits non-zero, record failure and skip.

**2b. Generate frontmatter (you, the model, do this)**

From the parser output, decide:
- `title` — use parser's title if good; otherwise improve it. Strip site names like " — TechCrunch".
- `domain` — pick exactly one from the seed list: `markets, ai, work, anime, fragrance, music, gaming, learning, personal, misc`.
- `tags` — 3–7 lowercase, hyphen-separated tags. Specific over generic.
- `key_concepts` — 2–5 noun phrases naming the core ideas.

**2c. Build the note ID**

`id = YYYY-MM-DD-slug` (today's date + short hyphenated slug of title, ASCII only, max ~8 words). Append `-2`, `-3` if collision in `notes/`.

**2d. Write the markdown file to `notes/{id}.md`**

```yaml
---
id: {id}
title: {title}
source:
  type: {source_type}
  url: {source_url or null}
  ingested_at: {ISO 8601 timestamp}
type: note
domain: {domain}
tags: [{tags}]
key_concepts: [{key_concepts}]
revision_history:
  - {YYYY-MM-DD}: created
---

# {title}

{body}
```

**2e. Index into SQLite + ChromaDB**

Tell the user to run:
```bash
python scripts/index_note.py notes/{id}.md
```

This single command handles SQLite insert, FTS update, and embedding in one shot. It is idempotent.

**2f. Archive the inbox item**

Tell the user to move the inbox file to `inbox/archive/`.

### 2-ALT. Aggregator promotion path (`.md` files)

**2-ALT-a. Read and validate**

Read the file's YAML frontmatter. Verify:
- `source.type == "aggregator_promotion"` — if missing, log failure and skip.
- `aggregator_ref` block is present — if missing, log warning but continue.
- `title`, `domain`, `tags`, `key_concepts` are all present.

If `domain` is not in the seed list, override to `misc`.

**2-ALT-b. Determine the note ID**

Use frontmatter `id` if present. Otherwise build `YYYY-MM-DD-slug` from today + title slug. Append `-2`, `-3` on collision.

**2-ALT-c. Write the note to `notes/{id}.md`**

- Preserve all frontmatter (especially `aggregator_ref` verbatim).
- Set `source.ingested_at` to current ISO timestamp.
- Default `type` to `synthesis` if absent.
- Ensure `id` field is present.
- Add `revision_history` entry: `- YYYY-MM-DD: promoted from aggregator`.
- Copy body verbatim.

**2-ALT-d. Index into SQLite + ChromaDB**

Tell the user to run:
```bash
python scripts/index_note.py notes/{id}.md
```

**2-ALT-e. Archive**

Tell the user to move the inbox `.md` file to `inbox/archive/`.

### 3. Summarize

Print:
- Successes: `{filename} → {note_id}` with the index command to run
- Failures: `{filename}: {error}`
- Any archive moves needed

### 4. Commit to git

After all index commands have been run, tell the user to commit:

```bash
git add notes/ inbox/ data/index.db
git commit -m "Ingest: {N} notes ({titles or domains})"
```

For Aggregator promotions:
```bash
git commit -m "Ingest: {N} promoted notes from Aggregator ({titles})"
```

## Failure handling

- Network errors fetching a URL → log and continue.
- Scanned/image PDFs → log that OCR is out of scope, continue.
- Malformed `.url` file → log and continue.
- `index_note.py` error → log and continue.

## Notes for the model

- Never call Claude for embeddings — `index_note.py` handles all of that locally.
- If you're unsure about domain/tags, prefer `misc` + descriptive tags over guessing.
- The model's only job is: read content, decide frontmatter fields, write the markdown file. Everything else is `index_note.py`.
