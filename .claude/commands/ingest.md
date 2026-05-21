---
description: Process everything in inbox/ into structured markdown notes, SQLite rows, and ChromaDB embeddings.
---

# /ingest

Process every item in `inbox/` (excluding `inbox/archive/`) into the Second Brain. Run this as a single batched session per the quota discipline rules in `CLAUDE.md`.

## Preconditions

- Confirm `data/index.db` exists. If not, run `python scripts/db_init.py` first.
- The venv must be active (`sentence-transformers`, `trafilatura`, `pypdf`, `chromadb` installed).

## Step-by-step

### 1. Enumerate inbox

List every file in `inbox/` matching `*.url`, `*.pdf`, `*.txt`, `*.md`. Skip `inbox/archive/` and any dotfiles. If the list is empty, print `Inbox is empty — nothing to ingest.` and exit cleanly (no-op, no commit).

**Two routing paths based on extension:**
- `.url`, `.pdf`, `.txt` → **standard ingest path** (Step 2 below — you parse, generate frontmatter, write to `notes/`).
- `.md` → **Aggregator promotion path** (Step 2-ALT below — frontmatter already exists, preserve it).

### 2. For each inbox item

Process items **one at a time**. If any item fails, log the failure and continue with the rest. Collect successes and failures for the final summary.

For each item:

**2a. Parse**

Pick the parser by extension:
- `.url` or `.txt` → `python scripts/parse_text.py <path>`
- `.pdf` → `python scripts/parse_pdf.py <path>`

The parser prints a JSON object with `source_type`, `source_url`, `title`, `body`. Capture it.

If the parser exits non-zero, record the failure (filename + stderr) and skip to the next item.

**2b. Generate frontmatter (you, the model, do this)**

From the parser output, decide:
- `title` — use the parser's title if good; otherwise improve it (concise, descriptive, no marketing fluff). Strip site names like " — TechCrunch".
- `domain` — pick exactly one from the seed list in `CLAUDE.md`: `markets, ai, work, anime, fragrance, music, gaming, learning, personal, misc`. Use `misc` only if nothing else fits.
- `tags` — 3–7 free-form lowercase tags, hyphen-separated multi-word. Specific over generic.
- `key_concepts` — 2–5 noun phrases naming the core ideas (not topics — concepts).
- `note_type` — `note` for ingested content. (Other types: `synthesis`, `finding`, `audit` — not produced by ingest.)

**2c. Build the note ID and filepath**

- `id` = `YYYY-MM-DD-slug` where date is today (the `currentDate` in this session) and slug is a lowercase, hyphenated short form of the title (max ~8 words, ASCII only).
- If a file with that ID already exists in `notes/`, append `-2`, `-3`, etc. until unique.
- `filepath` = `notes/{id}.md` (relative to repo root).

**2d. Write the markdown file**

Frontmatter format must match `CLAUDE.md` exactly:

```yaml
---
id: {id}
title: {title}
source:
  type: {source_type}
  url: {source_url or null}
  ingested_at: {ISO 8601 timestamp now}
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

**2e. Insert into SQLite**

Open `data/index.db` and INSERT one row into `notes` with: `id, title, filepath, source_type, source_url, note_type='note', domain, tags_json` (JSON-encoded list), `concepts_json` (JSON-encoded list), `created_at`, `updated_at` (same ISO timestamp).

Then INSERT into `notes_fts` (id, title, body) — the body is the raw extracted text (no frontmatter).

Use `INSERT OR REPLACE` so re-running on the same ID is idempotent.

**2f. Embed**

Run `python scripts/embed.py --id {id} --file {filepath}` — but pass only the body, not the frontmatter. Easiest: write the body to a temp file under `data/` first, or pipe via `--body` (small enough is fine).

The embed script is idempotent and will skip already-embedded IDs.

**2g. Archive the inbox item**

Move the original inbox file to `inbox/archive/`. Preserve the filename. If a conflict exists, append a timestamp suffix.

### 2-ALT. Aggregator promotion path (`.md` files)

These files come from the sibling Aggregator project with pre-populated frontmatter. Do **not** regenerate frontmatter — respect the contract.

**2-ALT-a. Read and validate**

Parse the markdown file's YAML frontmatter (use `python-frontmatter` or read manually). Verify:
- `source.type == "aggregator_promotion"` — if missing or different, treat as a malformed item, log the failure, skip.
- `aggregator_ref` block is present — if missing, log a warning but continue.
- `title`, `domain`, `tags`, `key_concepts` are all present.

If `domain` is not in the seed list (`markets, ai, work, anime, fragrance, music, gaming, learning, personal, misc`), override it to `misc` and note the override in the summary.

**2-ALT-b. Determine the note ID**

The Aggregator-written file is named something Aggregator chose. Derive the Second Brain `id`:
- If frontmatter already has `id`, use it.
- Otherwise, build `id = YYYY-MM-DD-slug` from today's date and a slug of the title.
- If an `id` collision exists in `notes/`, append `-2`, `-3` until unique.

**2-ALT-c. Write the note to `notes/{id}.md`**

Construct the final frontmatter:
- Preserve everything Aggregator sent (especially `aggregator_ref` verbatim).
- Set `source.ingested_at` to the current ISO timestamp.
- If `type` is absent, default to `synthesis`.
- Ensure `id` field is present.
- Add a `revision_history` entry: `- YYYY-MM-DD: promoted from aggregator` (if not already present).

The body content from the Aggregator file is copied verbatim.

**2-ALT-d. Insert into SQLite**

Same as 2e in the standard path. Use `source_type = "aggregator_promotion"`, `note_type = "synthesis"` (or whatever `type` resolved to).

**2-ALT-e. Embed**

Same as 2f. Pass the body (not frontmatter) to `scripts/embed.py`.

**2-ALT-f. Archive**

Move the Aggregator `.md` file to `inbox/archive/`. Preserve filename.

### 3. Summarize

Print a clean summary:
- Total items processed
- Successes (list of `{filename} → {note_id}`)
- Failures (list of `{filename}: {error}`)

### 4. Commit to git

If at least one note was successfully ingested, stage and commit:

```bash
git add notes/ inbox/ data/index.db
git commit -m "Ingest: {N} notes ({summary of titles or domains})"
```

If the batch was entirely or mostly Aggregator promotions, use a message like:

```bash
git commit -m "Ingest: {N} promoted notes from Aggregator ({titles})"
```

Do **not** commit `data/vectors/` (gitignored).

If nothing was ingested (all failures, or empty inbox), do not create a commit.

## Failure handling

- Network errors fetching a URL → log and continue.
- Scanned/image PDFs (no extractable text) → log clearly that OCR is out of scope, continue.
- Malformed `.url` file → log and continue.
- SQLite write error on one note → log and continue; do not abort the batch.

## Notes for the model

- This command is heavy on Claude tokens (one frontmatter pass per item). Batch the entire inbox in one run.
- Never call Claude for embeddings — always use `scripts/embed.py`.
- If you're unsure about domain/tags for an item, prefer `misc` + descriptive tags over guessing.
