# PersonalCurator_SecondBrain_Briefing

**Purpose**: Brief the Second Brain project about the Personal Curator system — what it is, how it will use Second Brain's data, and what needs to be done on Second Brain's side.

---

## What is Personal Curator

A separate local-first project owned by the same user. A personal recommendation engine that surfaces articles, essays, videos, podcasts, songs, films, books, courses, and skills across daily, weekly, monthly cadences plus on-demand picks.

Build status: planned, Phase 1 build pending. Phase 4 (promotion to Second Brain) is later.

---

## How Personal Curator will use Second Brain's data

### Read direction (Phase 1 onward)

**Access mode**: Read-only, enforced two ways.

Every Curator connection to Second Brain's SQLite uses:

```python
conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
conn.execute("PRAGMA query_only = ON")
```

URI-level `mode=ro` is the primary defense (OS won't allow writes). `query_only` is belt-and-suspenders. Connections are short-lived — opened, queried, closed within a single recommendation cycle. Never held across cycles. This means a Second Brain `/ingest` write happening concurrently with a Curator read will not produce a sustained lock.

**What it reads**:
- Second Brain's SQLite database at `data/index.db`
- Specifically:
  - `notes` table — `domain`, `note_type`, `tags_json`, `source_type` columns
  - Optionally: `findings` table for gap-driven recommendations

**What it uses the data for**:

Identifies which domains have crystallized notes and uses this as a *suppression* signal — Curator downweights recommendations on those domains, so it doesn't push introductory content on subjects you've already formed positions on.

**Suppression is weighted, not flat.** Curator's design acknowledges that most current notes are Aggregator promotions (synthesized from LLM chats, not deliberate original writing). Treating all notes equally would mean "chatted with an LLM about X → cluster promoted → note exists → X is now treated as covered" — which overstates actual position-formation.

To handle this, Curator applies tiered weights:

| Note attribute | Suppression weight |
|---|---|
| `source_type = url / pdf / text / audio / original` (your deliberate ingestion) | **Strongest** — you actively chose to capture this |
| `note_type = synthesis` (you or a system deliberately aggregated) | **Strong** |
| `source_type = aggregator_promotion` | **Moderate** — promoted from chats, not deliberate writing |
| `source_type = curator_promotion` (future) | **Weakest** — prevents recursive self-suppression |
| `note_type = finding` | **Inverted** — findings signal gap areas where new content is welcome, not suppression |

Suppression is also threshold-based: one promoted note in a domain barely suppresses; five originals + a synthesis heavily suppress.

**What it does NOT do**:
- Never writes to Second Brain's SQLite, ChromaDB, or `notes/` folder
- Never calls Second Brain's scripts or slash commands
- Never modifies anything outside the explicit write path below

### Write direction (Phase 4, later)

When the user reacts strongly to a recommended item, Personal Curator's `/promote-reaction` will write a single markdown file into Second Brain's `inbox/` — same Pattern 1 contract Aggregator already uses.

Frontmatter format:

```yaml
---
title: <synthesized title>
source:
  type: curator_promotion
  url: <original item URL if applicable>
  ingested_at: null              # Second Brain fills this in
curator_ref:
  promotion_id: <Curator promotions.id>
  item_id: <Curator item ID>
  reaction_id: <Curator reaction ID>
  promoted_at: <ISO timestamp>
  original_source: <e.g., "Stratechery", "3Blue1Brown">
  original_url: <original URL>
type: synthesis
domain: <one of seed domains>
tags: [<list>]
key_concepts: [<list>]
---

# <title>

<synthesized body>
```

Filename: `<YYYY-MM-DD>-curator-<slug>.md` in the inbox. The final note filename in `notes/` drops the `curator-` prefix — origin is encoded in `source.type`, not the filename. (Slug collisions across producers on the same day are already handled by Second Brain's existing `-2`/`-3` suffix logic.)

---

## What needs to be done on Second Brain's side

### Now: one small, recommended action

Add a one-line comment in `scripts/db_init.py` near the `notes` and `findings` tables — something like "external contract — read by Personal Curator (columns: domain, note_type, tags_json, source_type); coordinate schema changes." Cheap insurance against accidental breakage.

No code changes required for Curator Phase 1.

### Before Personal Curator Phase 4 ships: small `CLAUDE.md` update

When Curator Phase 4 is ready (writing `curator_promotion` notes to inbox), Second Brain needs three small updates to its `CLAUDE.md`:

1. **Source type enum** — Add `curator_promotion` to the list of allowed `source.type` values (the existing enum includes `aggregator_promotion`; add this alongside).
2. **Frontmatter block** — Document `curator_ref` as a valid top-level frontmatter block, used on notes with `source.type: curator_promotion`.
3. **`/ingest` behavior** — When processing a file with `source.type: curator_promotion`, follow the same path as `aggregator_promotion`: preserve the existing frontmatter, fill in `source.ingested_at`, default `type: synthesis`, and proceed through normal embedding/indexing.

These changes are minor — the existing Aggregator promotion path is the template.

### Standing concern

If the schema of `notes` (columns `domain`, `note_type`, `tags_json`, `source_type`) changes — renames, drops, type changes — or if `findings` schema changes and Curator is reading it, Personal Curator's reader scripts will break. Adding columns is safe (additive); the rest is breaking.

When making non-additive schema changes to these tables, mention it so the Curator side can be updated.

That's the entire contract.
