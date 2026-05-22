# System Design — Aggregator + Second Brain Pipeline

**Scope:** End-to-end design of the two-project knowledge pipeline: the LLM Aggregator (upstream) and the Second Brain (downstream), plus a worked test scenario covering `promote → ingest → ask → audit → synthesize`.

**Last updated:** 2026-05-22

---

## 1. The big picture

Two local-first repositories, owned by the same user, connected by a single one-way contract.

```
  ┌─────────────────────────────────────┐         ┌─────────────────────────────────────┐
  │          LLM AGGREGATOR             │         │           SECOND BRAIN             │
  │      (upstream — exploratory)        │         │      (downstream — curated)         │
  │                                     │         │                                     │
  │  1515 raw LLM conversations          │         │  notes/  ── markdown source of truth│
  │  (ChatGPT / Claude / Gemini)         │         │  data/index.db  ── SQLite + FTS5    │
  │         │                            │         │  data/vectors/  ── ChromaDB         │
  │         ▼                            │         │  webapp/  ── read-only viewer       │
  │  topic labelling (852 labels)        │         │         ▲                           │
  │         │                            │         │         │                           │
  │         ▼                            │         │   /ingest /ask /audit /synthesize   │
  │  clustering (33 clusters)            │         │         │                           │
  │         │                            │         │         │                           │
  │         ▼                            │         │         │                           │
  │  synthesis + /promote ───────────────┼────────►│   inbox/*.md  (the ONLY contract)   │
  │                                     │  writes  │                                     │
  └─────────────────────────────────────┘  .md     └─────────────────────────────────────┘

           ONE-WAY FLOW.  No reverse coupling. No system-to-system calls.
           The entire interface is: a markdown file appearing in inbox/.
```

**Why two projects, not one:**
- Different data models — conversations are high-volume and exploratory; notes are low-volume and deliberate.
- Different sensitivity — Aggregator holds raw work-sensitive material; Second Brain holds intentional curated knowledge.
- Different access patterns — Aggregator does pattern analysis over a corpus; Second Brain does targeted retrieval.
- Loose coupling — either side can evolve without breaking the other, as long as the frontmatter spec holds.

---

## 2. Upstream — the LLM Aggregator

The Aggregator turns scattered LLM chat history into candidate knowledge.

| Stage | What happens | Output |
|-------|--------------|--------|
| **Import** | Pull conversation exports from ChatGPT, Claude, Gemini | 1515 conversations in local store |
| **Label** | Assign topic labels to each conversation | 852 topic labels |
| **Cluster** | Group related conversations by topic similarity | 33 labelled clusters |
| **Synthesize** | For a chosen cluster/topic, write a single coherent markdown synthesis | Draft note |
| **Promote** | `/promote` writes the synthesis as a `.md` file into Second Brain's `inbox/` | `inbox/<slug>.md` |

The promotion source can be a **cluster** (many conversations), a **topic** (a label group), or a single **conversation**.

### What `/promote` writes

A markdown file with fully-populated frontmatter — the handoff contract:

```yaml
---
title: <synthesized title>
source:
  type: aggregator_promotion
  url: null
  ingested_at: null              # Second Brain fills this in
aggregator_ref:                  # AUDIT TRAIL — preserved verbatim, never edited
  promotion_id: <Aggregator promotions.id>
  source_type: cluster | topic | conversation
  source_id: <Aggregator source ID>
  promoted_at: <ISO timestamp>
  provider_breakdown:
    chatgpt: <count>
    claude: <count>
    gemini: <count>
  conversation_ids: [<list of source conversation IDs>]
type: synthesis
domain: <one of the 10 seed domains>
tags: [<list>]
key_concepts: [<list>]
---

# <title>

<body — synthesized by Aggregator>
```

The `aggregator_ref` block is the **audit trail back to the source conversations**. Second Brain treats it as immutable.

---

## 3. The contract — `inbox/`

The complete interface between the two systems is a markdown file appearing in `inbox/`.

**Invariants:**
- One-directional. Aggregator writes; Second Brain reads. Nothing flows back.
- No notifications. Second Brain discovers promotions only by enumerating `inbox/` on the next `/ingest`.
- No shared state. Second Brain never touches Aggregator's SQLite, ChromaDB, or conversation files — and vice versa.
- Format trust. Second Brain trusts the frontmatter spec. If Aggregator changes it, Second Brain needs updating.
- Seed-domain coupling. Aggregator hardcodes Second Brain's 10 seed domains. If that list changes, Aggregator must be told.

**Seed domains (top-level):** `markets, ai, work, anime, fragrance, music, gaming, learning, personal, misc`

---

## 4. Downstream — the Second Brain

### 4.1 Storage layers

| Layer | Path | Role | Rebuildable? |
|-------|------|------|--------------|
| **Markdown** | `notes/*.md` | Source of truth. Every note. | No — this is canonical |
| **SQLite** | `data/index.db` | Metadata table `notes` + FTS5 `notes_fts` + `relationships` + `findings` | Yes — from markdown |
| **ChromaDB** | `data/vectors/` | Local embedding store for semantic search | Yes — from markdown |
| **Web app** | `webapp/` | FastAPI backend + React viewer. Read-only. Never calls an LLM. | Yes — derived view |

Core principle: **markdown is source of truth.** SQLite and ChromaDB are derivable caches. If they corrupt, regenerate with `scripts/reindex_all.py`.

### 4.2 Note format

Every file in `notes/` is markdown with YAML frontmatter:

```yaml
---
id: 2026-05-22-some-slug          # YYYY-MM-DD-slug
title: Human-readable title
source:
  type: original | url | pdf | text | audio | aggregator_promotion
  url: null
  ingested_at: 2026-05-22T12:00:00
type: note | synthesis | finding | audit
domain: <one of 10 seed domains>
tags: [3-7 lowercase hyphenated tags]
key_concepts: [2-5 noun phrases]
revision_history:
  - 2026-05-22: created
---

# Title
Body in markdown.
```

### 4.3 The reasoning boundary

This is the most important design decision in Second Brain.

```
  LOCAL COMPUTE (free, unlimited)        │   CLAUDE CODE (metered, Pro plan)
  ───────────────────────────────       │   ──────────────────────────────────
  • Embeddings (sentence-transformers)   │   • Frontmatter generation on ingest
  • Vector search (ChromaDB)             │   • Audit reasoning (contradiction/gap)
  • FTS keyword search (SQLite)          │   • Synthesis writing
  • Relationship detection (cosine sim)  │   • /ask answer synthesis
  • Parsing (trafilatura, pypdf)         │   • Judgement, nuance, cross-note logic
  • Web app retrieval + rendering        │
```

**Nothing in this system calls a paid LLM API.** All embeddings run locally. All reasoning happens inside an interactive Claude Code session (Pro plan, no API billing). The web app is pure retrieval. This is the "quota discipline" the project is built around — and it is exactly the boundary the LMStudio fallback (see `LMSTUDIO_FALLBACK.md`) is designed to cover when Claude Code is unavailable.

### 4.4 Python helpers (`scripts/`)

| Script | Purpose |
|--------|---------|
| `db_init.py` | Create SQLite schema (`notes`, `notes_fts`, `relationships`, `findings`) |
| `parse_url.py` / `parse_text.py` / `parse_pdf.py` | Extract `{source_type, source_url, title, body}` JSON from inbox items |
| `embed.py` | `embed_note(id, body)` — local embedding into ChromaDB; skips if already embedded |
| `index_note.py` | **Unified indexer** — SQLite insert + FTS update + embed + relationship detection, in one idempotent command |
| `detect_relationships.py` | Cosine similarity across embedded notes; writes `relationships` rows |
| `search.py` | Hybrid / semantic / FTS retrieval — `python scripts/search.py "<q>" -k 10 --mode hybrid` |
| `reindex_all.py` | Rebuild SQLite + ChromaDB from `notes/` (disaster recovery) |

`index_note.py` is the workhorse. It is idempotent: `INSERT OR REPLACE` + embed-skip means re-running on the same note is safe.

### 4.5 The four slash commands

| Command | Local part | Claude part | Output |
|---------|-----------|-------------|--------|
| `/ingest` | parse, index, embed, archive, commit | decide frontmatter (domain/tags/concepts) per item | new `type: note` / `synthesis` notes |
| `/ask <q>` | hybrid search retrieves top-k | synthesize a cited answer from note bodies | answer + optional saved synthesis note |
| `/audit <domain>` | load all notes in a domain | reason about contradictions / gaps / tensions / stale claims | `findings` rows + `type: finding` note |
| `/synthesize <topic>` | hybrid search retrieves relevant notes | write structured output (brief/essay/memo/freeform) | `type: synthesis` note |

---

## 5. End-to-end data flow

```
  Aggregator cluster
        │  /promote
        ▼
  inbox/2026-05-22-aggregator-<slug>.md          ← contract boundary
        │  /ingest  (Step 2-ALT: aggregator promotion path)
        │    • respect existing frontmatter
        │    • preserve aggregator_ref verbatim
        │    • fill source.ingested_at
        │    • default type = synthesis
        ▼
  notes/2026-05-22-<slug>.md                     ← markdown source of truth
        │  python scripts/index_note.py notes/<id>.md
        ├──────────────► SQLite notes + notes_fts  (metadata + keyword index)
        ├──────────────► ChromaDB                  (embedding for semantic search)
        └──────────────► relationships table       (cosine-similar note links)
        │  move inbox file → inbox/archive/
        │  git commit
        ▼
  Queryable knowledge
        ├──► /ask        — retrieve + cited answer
        ├──► /audit      — contradiction / gap detection → findings
        ├──► /synthesize — structured multi-note output
        └──► webapp/     — browse + non-LLM search
```

---

## 6. Test scenario — full round trip

A worked example: promote one cluster from the Aggregator and carry it all the way through Second Brain.

> Assumes: `data/index.db` exists (`python scripts/db_init.py` if not), and the venv is active with `sentence-transformers`, `trafilatura`, `pypdf`, `chromadb` installed.

### Step 0 — Setup check

```powershell
cd "c:\Users\sibes\Documents\AI Projects\Second Brain"
.\.venv\Scripts\Activate.ps1
Test-Path data\index.db          # must be True
```

### Step 1 — Promote (Aggregator side)

In the **Aggregator** project's Claude Code session:

```
/promote cluster 11
```

Aggregator synthesizes cluster 11 and writes the file:

```
inbox/2026-05-22-aggregator-drinks-beverages-coffee-ice-cream-food.md
```

with `source.type: aggregator_promotion`, a populated `aggregator_ref` block (`promotion_id: 34`, `conversation_ids: [...]`), `domain: personal`, tags, and a synthesized body.

> The two projects never call each other. The promotion is "done" the moment the file lands in `inbox/`.

### Step 2 — Ingest (Second Brain side)

In the **Second Brain** Claude Code session:

```
/ingest
```

What happens:
1. Enumerate `inbox/` — finds the `.md` file → routes to the **Aggregator promotion path**.
2. Read frontmatter, validate `source.type == aggregator_promotion`, confirm `aggregator_ref` present.
3. Domain `personal` is in the seed list → keep it.
4. Write `notes/2026-05-22-drinks-beverages-coffee-ice-cream-food.md` — `aggregator_ref` copied verbatim, `source.ingested_at` set to now, `type: synthesis`, `revision_history` entry added.
5. Claude prints the index command:

```powershell
python scripts/index_note.py notes/2026-05-22-drinks-beverages-coffee-ice-cream-food.md
```

This single command does SQLite insert + FTS + embed + relationship detection.

6. Archive the inbox item:

```powershell
Move-Item inbox\2026-05-22-aggregator-drinks-beverages-coffee-ice-cream-food.md inbox\archive\
```

7. Commit:

```powershell
git add notes/ inbox/ data/index.db
git commit -m "Ingest: 1 promoted note from Aggregator (Drinks and Beverages)"
```

### Step 3 — Verify retrieval (local, no Claude)

```powershell
python scripts/search.py "best coffee brewing ratio" -k 5 --mode hybrid
```

Expect a JSON hit for the drinks note with a non-trivial score — confirms SQLite, FTS, and ChromaDB are all consistent.

### Step 4 — Ask

```
/ask how should I brew Blue Tokai coffee?
```

Flow: `search.py` retrieves top-k → Claude reads bodies of hits scoring ≥ 0.15 → writes a cited answer → prints a **Sources** list → offers to save as a synthesis note.

Expected answer cites `[Drinks and Beverages](notes/2026-05-22-drinks-beverages-coffee-ice-cream-food.md)` with the pour-over 1:15 / 93 °C / medium-coarse detail.

### Step 5 — Audit

```
/audit personal
```

Flow: glob `notes/*.md`, filter `domain: personal`, read up to 12 bodies → Claude reasons about contradictions / gaps / tensions / stale claims → writes findings to the `findings` table (via a temp `scripts/_audit_insert.py`) → writes `notes/2026-05-22-audit-personal.md` → index it.

Example finding this surfaced in practice: the Saridon (propyphenazone) recommendation in the GI note vs. active warfarin therapy in the cardiac note — a real drug-interaction risk neither note cross-referenced.

### Step 6 — Synthesize

```
/synthesize personal health stack --format brief
```

Flow: `search.py` retrieves health-related notes → Claude writes a `brief` (summary + 3-5 bullets + open questions) → saves `notes/2026-05-22-synthesis-personal-health-stack.md` → index it → commit.

### Step 7 — Browse (web app, no Claude at all)

```powershell
# backend
cd webapp\backend ; uvicorn main:app --reload
# frontend
cd webapp\frontend ; npm run dev      # http://localhost:5173
```

The viewer lists notes, renders markdown, and offers non-LLM FTS search. It never calls an LLM — pure retrieval.

### Round-trip summary

```
/promote (Aggregator)  →  inbox/*.md  →  /ingest  →  notes/*.md + index.db + vectors/
                                                          │
                                   ┌──────────────────────┼───────────────────────┐
                                   ▼                       ▼                       ▼
                              /ask (cited)         /audit (findings)      /synthesize (notes)
```

---

## 7. Failure handling & idempotency

| Concern | Design response |
|---------|-----------------|
| Bad inbox item (network error, scanned PDF, malformed `.url`) | Log the failure, continue with the rest, summarize at the end. No silent failures. |
| Re-running `/ingest` | `index_note.py` is `INSERT OR REPLACE` + embed-skip → safe to re-run. |
| SQLite / ChromaDB corruption | Rebuild from `notes/` with `reindex_all.py`. Markdown is canonical. |
| Same cluster promoted twice (delta/update) | Treated as a normal new note. A `/supersede` command can be added later for explicit version chains. |
| Destructive ops (deletes, schema migration, full reindex) | Require explicit user confirmation. |
| Quota pressure | Batch all inbox items into one `/ingest` session; embeddings always local; `/audit` and `/synthesize` confirmed before large scopes. |

---

## 8. Design constraints (do not violate)

- Second Brain must **never** read or write Aggregator's internal state, or call its scripts.
- The `aggregator_ref` block is **never** edited or stripped — it is an audit trail.
- The web app **never** calls an LLM.
- Embeddings are **always** local — never ask Claude to embed.
- One git commit per `/ingest` run.
- If a Second Brain feature seems to need reaching into Aggregator: stop and ask. The answer is almost always to extend the markdown handoff, not to add direct integration.
