# Phase 1 Build Prompt — Second Brain

Paste the entire contents of this file into a fresh Claude Code session, in an empty repo where `CLAUDE.md` has already been placed at the root.

---

## Task

Build Phase 1 of the Second Brain system as defined in `CLAUDE.md`.

Phase 1 scope is: **Capture & Store** — reliably ingest URLs, PDFs, and plain text into structured markdown notes, indexed in SQLite, embedded in ChromaDB, and browsable through a local web app.

Audio ingestion (Phase 1.5) is out of scope for now.

## Order of work

Build in this order. Do not skip ahead. Confirm with me before moving to the next step.

### Step 1 — Scaffolding
Create the full folder structure per `CLAUDE.md`. Add `.gitignore` (ignore `data/vectors/`, `__pycache__/`, `node_modules/`, `inbox/archive/`). Initialize git. Create a `requirements.txt` and a `webapp/package.json` with the right dependencies.

### Step 2 — Python helpers
Build the scripts in `scripts/`:

- `db_init.py` — Creates SQLite schema per `CLAUDE.md`. Idempotent.
- `parse_url.py` — Takes a URL, uses `trafilatura` to extract clean text + title. Returns dict.
- `parse_pdf.py` — Takes a PDF path, uses `pypdf` to extract text. Returns dict.
- `parse_text.py` — Takes a text file path, reads it. Returns dict.
- `embed.py` — Takes a note ID and body text, generates embedding with `sentence-transformers`, stores in ChromaDB. Idempotent — checks if already embedded.
- `search.py` — Takes a query string and k. Embeds the query, searches ChromaDB, optionally combines with SQLite FTS, returns top-k notes with scores.

Each script should be runnable standalone with simple CLI args, plus importable as a module.

### Step 3 — The `/ingest` slash command
Create `.claude/commands/ingest.md` with the full instructions for Claude Code to:

1. List all items in `inbox/` (`.url`, `.pdf`, `.txt`)
2. For each item, call the appropriate parser to extract raw text
3. Read the extracted text, then generate frontmatter fields: `title`, `domain` (from seed list), `tags`, `key_concepts`. Use the conventions in `CLAUDE.md`.
4. Write the structured markdown file to `notes/` with the correct filename pattern
5. Insert a row into the SQLite `notes` table
6. Update the FTS index
7. Call `embed.py` to embed the new note
8. Move the processed inbox item to `inbox/archive/`
9. At the end, summarize what was ingested and commit to git

The command should handle failures per item gracefully and continue processing the rest.

### Step 4 — The web app
Build the read-only viewer at `webapp/`:

- **Backend**: FastAPI at `webapp/backend/main.py` with these endpoints:
  - `GET /api/notes` — list all notes with metadata (sortable, filterable by tag/domain)
  - `GET /api/notes/{id}` — full note with body rendered
  - `GET /api/tags` — list of all tags with counts
  - `GET /api/domains` — list of all domains with counts
- **Frontend**: Vite + React at `webapp/frontend/` with:
  - A sidebar listing domains and tags
  - A main list view of notes (title, date, domain, tags)
  - A detail view that renders markdown when a note is clicked
  - Clean, minimal styling (no Tailwind required, plain CSS is fine for now)
  - No search bar yet — that's Phase 2

The backend reads markdown files from disk and queries SQLite directly. It does not call Claude.

### Step 5 — Smoke test
Walk me through:
1. Adding a sample URL, PDF, and text file to `inbox/`
2. Running `/ingest`
3. Starting the backend and frontend
4. Browsing the resulting notes in the web app

If any step fails, debug before declaring Phase 1 done.

## Done-when

Phase 1 is complete when all of the following are true:

- [ ] Folder structure matches `CLAUDE.md` exactly
- [ ] `requirements.txt` installs cleanly into a fresh venv
- [ ] `webapp/package.json` installs cleanly
- [ ] `db_init.py` creates the schema without errors
- [ ] All three parsers (URL, PDF, text) produce clean output on sample inputs
- [ ] `/ingest` successfully processes a mixed batch of inbox items in one run
- [ ] Notes appear in `notes/` with valid frontmatter
- [ ] SQLite has correct rows for each ingested note
- [ ] ChromaDB has correct embeddings for each ingested note
- [ ] FastAPI backend serves all four endpoints correctly
- [ ] React frontend lists notes, filters by domain/tag, and renders note detail
- [ ] Re-running `/ingest` on an empty inbox is a no-op
- [ ] Re-running `/ingest` with the same content (if forced) does not duplicate entries
- [ ] Git history has one commit per ingest run

## Working agreement

- After completing each step, stop and summarize what was built. Wait for me to confirm before moving on.
- If you hit any ambiguity not covered in `CLAUDE.md`, ask before assuming.
- Do not optimize prematurely. Phase 1 prioritizes correctness over performance.
- Do not add features outside this phase's scope, even if they seem useful.

Begin with Step 1.
