# Second Brain — Project Instructions

## Purpose

A local-first personal knowledge system. Markdown is the source of truth. Claude Code is the reasoning engine. The web app is a read-only viewer. Nothing here calls a paid LLM API — all reasoning happens inside Claude Code sessions (Pro plan), all embeddings run locally.

## Architecture

```
secondbrain/
├── CLAUDE.md                # This file
├── .claude/
│   └── commands/            # Custom slash commands
│       ├── ingest.md
│       ├── ask.md
│       ├── audit.md
│       └── synthesize.md
├── inbox/                   # Drop new content here (.url, .pdf, .txt, or .md from Aggregator)
├── notes/                   # Processed markdown files (source of truth)
├── data/
│   ├── index.db             # SQLite metadata + FTS index
│   └── vectors/             # ChromaDB local store
├── scripts/                 # Python helpers (parsing, embedding, search)
│   ├── parse_url.py
│   ├── parse_pdf.py
│   ├── parse_text.py
│   ├── embed.py
│   ├── search.py
│   └── db_init.py
├── webapp/                  # Browser UI (read-only)
│   ├── index.html
│   ├── app.js
│   └── styles.css
└── docs/
    └── conventions.md       # Detailed conventions (referenced, not loaded by default)
```

## Tech stack

- **Storage**: Markdown files (`notes/`) + SQLite (`data/index.db`)
- **Embeddings**: `sentence-transformers` with `all-MiniLM-L6-v2` (local, free)
- **Vector store**: ChromaDB (local persistent client at `data/vectors/`)
- **URL parsing**: `trafilatura`
- **PDF parsing**: `pypdf`
- **Backend (web app)**: FastAPI serving JSON from filesystem + SQLite
- **Frontend**: Vite + React, no external auth, runs at `localhost:5173`
- **Versioning**: git, with one commit per ingest run

## Note format

Every note in `notes/` is a markdown file with YAML frontmatter:

```yaml
---
id: 2026-05-18-gold-cycle-thesis
title: Long-term gold price cycle thesis
source:
  type: original      # one of: original, url, pdf, text, audio, aggregator_promotion
  url: null
  ingested_at: 2026-05-18T10:30:00
type: note            # one of: note, synthesis, finding, audit
domain: markets       # top-level domain from seed list
tags: [gold, commodities, cycles, macro]
key_concepts: [secular cycles, monetary debasement, real rates]
revision_history:
  - 2026-05-18: created
---

# Long-term gold price cycle thesis

(Body content in markdown)
```

Filenames follow `YYYY-MM-DD-slug.md`.

### Promoted notes from Aggregator (sibling project)

The LLM Aggregator project writes markdown files directly into `inbox/` with pre-populated frontmatter. These items have `source.type: aggregator_promotion` and carry an additional `aggregator_ref` block that is an audit trail back to the originating conversations. The contract:

```yaml
---
title: <synthesized title>
source:
  type: aggregator_promotion
  url: null
  ingested_at: null              # /ingest fills this in
aggregator_ref:                  # preserve verbatim — audit trail
  promotion_id: <Aggregator promotions.id>
  source_type: cluster | topic | conversation
  source_id: <Aggregator source ID>
  promoted_at: <ISO timestamp>
  provider_breakdown:
    chatgpt: <count>
    claude: <count>
    gemini: <count>
  conversation_ids: [<list>]
type: synthesis
domain: <one of seed domains>
tags: [<list>]
key_concepts: [<list>]
---
```

When `/ingest` sees `source.type: aggregator_promotion`:
1. **Respect existing frontmatter** — title, domain, tags, key_concepts, `aggregator_ref`. Do not regenerate them. Override `domain` only if it falls outside the seed taxonomy.
2. **Preserve `aggregator_ref` verbatim** — never edit or strip it.
3. **Fill in `source.ingested_at`** with the current ISO timestamp.
4. **Default `type` to `synthesis`** (promoted notes are derived artifacts, not raw captures).
5. **Index normally** — SQLite, FTS, ChromaDB.
6. **Commit message** should indicate the note(s) came from Aggregator (e.g. `Ingest: 1 promoted note from Aggregator (<title>)`).

Second Brain never reads Aggregator's internal state or calls Aggregator's scripts — the inbox file is the entire contract. See `SECOND_BRAIN_BRIEFING.md` for the full integration context.

## Seed domains (top-level)

```
markets, ai, work, anime, fragrance, music, gaming, learning, personal, misc
```

Sub-tags are free-form within these domains. Claude assigns them on ingest.

## Slash commands

- `/ingest` — Process everything in `inbox/`. Structure each item with Claude, write markdown to `notes/`, update SQLite, embed in ChromaDB. Move processed items to `inbox/archive/`. Commit to git.
- `/ask <question>` — Embed the question, retrieve top-k notes via ChromaDB + SQLite FTS hybrid search, synthesize an answer citing sources inline.
- `/audit <domain>` — Sample notes within a domain, identify contradictions, log findings as `type: finding` notes.
- `/synthesize <topic> --format <brief|essay|memo|freeform>` — Pull relevant notes, produce a structured output, save as a `type: synthesis` note.

Each command's full instructions live in `.claude/commands/<name>.md`.

## Relationship vocabulary (constrained)

Connections between notes use one of these types only:

- `extends` — Note B builds on Note A's idea
- `contradicts` — Note B disagrees with Note A
- `example_of` — Note B is a concrete instance of Note A's concept
- `related_concept` — Notes share thematic ground without dependence
- `source_for` — Note B is evidence cited in Note A

Stored in `relationships` table with a one-sentence description.

## SQLite schema

```sql
CREATE TABLE notes (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  filepath TEXT NOT NULL,
  source_type TEXT NOT NULL,
  source_url TEXT,
  note_type TEXT NOT NULL,
  domain TEXT NOT NULL,
  tags_json TEXT NOT NULL,
  concepts_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE VIRTUAL TABLE notes_fts USING fts5(
  id UNINDEXED, title, body, content=''
);

CREATE TABLE relationships (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  note_a TEXT NOT NULL,
  note_b TEXT NOT NULL,
  type TEXT NOT NULL,
  description TEXT NOT NULL,
  created_at TEXT NOT NULL,
  FOREIGN KEY (note_a) REFERENCES notes(id),
  FOREIGN KEY (note_b) REFERENCES notes(id)
);

CREATE TABLE findings (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  kind TEXT NOT NULL,
  content TEXT NOT NULL,
  related_notes_json TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'open',
  created_at TEXT NOT NULL
);
```

## Quota discipline (Claude Pro plan)

These rules exist because Claude Pro has session and weekly limits. Honor them:

1. **Never re-embed an already-embedded note.** Check SQLite first.
2. **Batch ingestions.** One `/ingest` run processes everything in `inbox/` in a single session.
3. **Embedding is local.** Never call Claude for embeddings — use `scripts/embed.py`.
4. **Web app never calls Claude.** UI is pure retrieval and rendering.
5. **`/audit` and `/synthesize` are heavy.** Confirm with the user before running on large scopes.
6. **Search-only operations (filter, browse, FTS query) never invoke Claude.**

## Build phases

Build phases sequentially. Do not start Phase N+1 until N's done-when criteria pass.

- **Phase 1** — Capture & Store: URL/PDF/text ingestion, markdown + SQLite + ChromaDB storage, web viewer
- **Phase 1.5** — Audio ingestion via local Whisper
- **Phase 2** — Retrieval & Query: `/ask` with citations, web UI search bar (non-LLM)
- **Phase 3** — Automatic Connection: relationship detection on ingest, related-notes view in UI
- **Phase 4** — Contradiction & Gap Detection: `/audit` and `/gaps` commands, findings view
- **Phase 5** — Synthesis & Output: `/synthesize` with templates, synthesis notes as first-class entries

Detailed phase specs live in `docs/phases.md` (load only when working on a specific phase).

## Working principles

- **Markdown is source of truth.** SQLite and ChromaDB are derivable. If they get corrupted, regenerate from markdown.
- **Idempotent operations.** Re-running any command on the same input should produce the same result.
- **No silent failures.** If an ingest item fails, log it and continue with the rest, then summarize at the end.
- **Confirm destructive actions.** Deletions, schema migrations, and full re-indexes require explicit user confirmation.
- **Commit per ingest.** After a successful `/ingest`, commit all changes to git with a message listing what was added.

## When uncertain

- Schema or convention question → check this file and `docs/conventions.md`
- Phase scope question → check `docs/phases.md`
- Anything else → ask the user before guessing
