# Second Brain — Cross-Project Briefing

**Purpose of this document**: Keep the Second Brain project aware of its sibling project (LLM Aggregator), the current state of both, and the interdependencies between them. Load this file at the start of any Claude Code session where integration work or cross-project coordination is relevant.

**Last updated**: 2026-05-21

---

## WHO

**User**: Sibesh Behera (Punkrocker) — operates as a PM/BA, builds personal-use tools with Claude Code on a Pro plan.

**Sibling project**: LLM Aggregator — a separate local-first repository, owned by the same user.

**This project (Second Brain)**: The downstream system. The curated knowledge repository. Receives material from Aggregator and from user's direct ingestion (URLs, PDFs, text).

**Relationship**: Aggregator produces refined material. Second Brain receives, integrates, and preserves it. One-directional flow: Aggregator → Second Brain. No reverse coupling.

---

## WHY

**Why Second Brain exists**:
A local-first repository of the user's curated, durable knowledge. Markdown is the source of truth. Reasoning lives in Claude Code sessions. The web app is a viewer. The system is designed to compound in value over time: notes become inputs to future synthesis, contradictions get surfaced, gaps get identified.

**Why Second Brain receives from Aggregator**:
The user's most valuable raw thinking is scattered across LLM conversations. Without Aggregator, that material is invisible. Aggregator identifies clusters of related thinking worth preserving and hands them off to Second Brain for durable storage and structured querying. This closes the loop between exploratory thinking (conversations) and curated knowledge (notes).

**Why they remain separate projects**:
- Different data models (conversations are exploratory and high-volume; notes are deliberate and lower-volume)
- Different sensitivity profiles (Aggregator holds raw, work-sensitive material; Second Brain holds intentional knowledge)
- Different access patterns (Aggregator: pattern analysis; Second Brain: targeted retrieval)
- Loose coupling allows either project to evolve without breaking the other

---

## WHEN

### Current state (as of 2026-05-21)

**Second Brain**: Phase 1 (~80% complete).
- Scaffolding done — folder structure, `.gitignore`, `requirements.txt`, `webapp/frontend/package.json`, git initialized
- Python helpers built — `db_init.py`, `parse_url.py`, `parse_pdf.py`, `parse_text.py`, `embed.py`, `search.py` (ChromaDB empty-metadata bug fixed)
- `/ingest` slash command written
- Web app built — FastAPI backend (4 endpoints + health), React/Vite frontend with markdown rendering
- **Pending**: Step 5 smoke test — drop sample files in `inbox/`, run `/ingest`, verify end-to-end

**Aggregator**: All 5 phases complete and operational.
- 1515 conversations imported (ChatGPT, Claude, Gemini)
- 852 topic labels, 33 labeled clusters
- All slash commands functional
- **Pending**: `second_brain_inbox_path` in Aggregator's `config/settings.json` is null. Must be set before `/promote` works.

### Sequencing dependencies

| Step | Owner | Blocks |
|---|---|---|
| Phase 1 smoke test passes | Second Brain | Integration cannot be tested |
| Phase 2 built (`/ask` + UI search) | Second Brain | Promoted notes remain write-only until queryable |
| `CLAUDE.md` updated for Aggregator promotion source type | Second Brain | Aggregator promotions cannot be cleanly typed |
| Aggregator `/promote` writes to inbox | Aggregator | Integration is one-sided until this works |
| End-to-end round trip tested | Both | Integration claim unverified |

### Build priority going forward

1. **Immediate**: Complete Phase 1 smoke test
2. **Next**: Phase 2 — `/ask` with citations + non-LLM search bar in UI
3. **Then**: Update `CLAUDE.md` to accept Aggregator promotions
4. **Then**: Test end-to-end integration with one promoted cluster
5. **Future phases**: Phase 1.5 (audio), Phase 3 (relationship detection), Phase 4 (audit/gaps), Phase 5 (synthesis)

---

## HOW

### Integration pattern (locked)

**Pattern 1 — Loose coupling via inbox**:
Aggregator writes a markdown file directly into Second Brain's `inbox/` directory. Second Brain's `/ingest` processes it on the next run, treating it like any other inbox item. No direct system-to-system calls.

### What Second Brain must support

When `/ingest` encounters a file with `source.type: aggregator_promotion`, it must:

1. **Accept the existing frontmatter** — title, domain, tags, key_concepts, `aggregator_ref` block are pre-populated by Aggregator. Second Brain should respect them by default, but may override `domain` or `tags` if they don't match the seed taxonomy.
2. **Preserve the `aggregator_ref` block** verbatim in the final note. This is the audit trail back to source conversations.
3. **Set `source.ingested_at`** to the current timestamp.
4. **Treat the note as `type: synthesis`** by default — promoted notes are derived artifacts, not raw captures.
5. **Add to SQLite and ChromaDB** through the normal pipeline.
6. **Commit to git** with a commit message indicating it's a promoted note from Aggregator.

### Frontmatter spec — what Aggregator will send

```yaml
---
title: <synthesized title>
source:
  type: aggregator_promotion
  url: null
  ingested_at: null              # Second Brain fills this in
aggregator_ref:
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

# <title>

<body content synthesized by Aggregator>
```

### Required updates to Second Brain `CLAUDE.md`

When integration work begins, the following changes must be made to `CLAUDE.md`:

1. **Source type enum**: Add `aggregator_promotion` to the allowed `source.type` values (currently: `original, url, pdf, text, audio`).
2. **New optional frontmatter block**: Document `aggregator_ref` as a valid top-level frontmatter block on notes with `source.type: aggregator_promotion`.
3. **`/ingest` behavior addendum**: When processing a file with `source.type: aggregator_promotion`, preserve the existing frontmatter, fill in `source.ingested_at`, default `type` to `synthesis` if not specified, and proceed through normal embedding/indexing.

### Idempotency considerations

- The user may receive an "update" or "append delta" promotion from Aggregator for a previously-promoted topic
- Second Brain should handle these as normal new notes — the `superseded_by` link in frontmatter (if present) is informational, not enforced
- A `/supersede <old_id> <new_id>` command can be added later if the user wants explicit version chains

---

## Dependencies Second Brain has on Aggregator

1. **None at runtime**. Second Brain operates fully without Aggregator existing.
2. **Format compliance**: When promotions arrive, Second Brain trusts Aggregator's frontmatter format. If Aggregator changes the spec, Second Brain may need updates.
3. **Domain/tag alignment**: Aggregator hardcodes Second Brain's seed domains. If Second Brain's domain list changes, Aggregator must be updated. Communicate any change.

---

## What Second Brain must NOT assume about Aggregator

- That Aggregator will continue to exist or be maintained
- That every Aggregator-promoted note is high quality (some may need editing or rejection)
- That Aggregator's tags align perfectly with Second Brain's tag conventions
- That the same source cluster won't be promoted multiple times (update/delta mode)
- That Aggregator will notify Second Brain of anything — the only contact is files appearing in `inbox/`

---

## What Second Brain must NOT do

- Read or write Aggregator's internal state (SQLite, ChromaDB, conversation files)
- Call Aggregator's scripts or slash commands
- Modify the `aggregator_ref` block on a promoted note (it's an audit trail)
- Notify Aggregator when a promoted note is ingested, edited, or deleted

---

## Open items requiring coordination with Aggregator

1. **`CLAUDE.md` update**: Once Phase 1 smoke test passes, update `CLAUDE.md` to formally accept `aggregator_promotion` source type and `aggregator_ref` block. — *Pending Phase 1 completion*
2. **Round-trip test**: Aggregator's `/promote` writes one cluster to inbox; Second Brain's `/ingest` processes it; verify the resulting note is well-formed. — *Pending integration coding on both sides*
3. **Seed domain stability**: If Second Brain's seed domain list is ever changed, notify the Aggregator project so its hardcoded list can be updated. — *Standing concern*

---

## Working principle for Claude Code sessions on this project

When working on Second Brain, treat Aggregator as a **black box that occasionally drops markdown files into the configured `inbox/`**. Do not assume anything about Aggregator's internals. The only contract between the two systems is the frontmatter format spec above.

If a feature in Second Brain seems to require reaching into Aggregator, stop and ask the user — the right answer is almost always to expose what's needed via the markdown handoff, not direct integration.

---

## Refresh & staleness awareness

Second Brain's content currency depends on:

1. **User's direct ingestion** of URLs, PDFs, text — at user's pace
2. **Aggregator promotions** — at the rate the user runs Aggregator's `/weekly` and chooses to promote

Both systems will need maintenance features eventually:

- **In Second Brain**: `/prune` (archive low-value notes), `/reindex` (re-embed if model changes), `/supersede` (mark version chains)
- **In Aggregator**: `/refresh-status`, `/refresh-all`, delta-only topic/cluster passes

These maintenance phases should be built when staleness starts causing pain, not speculatively. Estimated trigger: 4–6 weeks of active use.
