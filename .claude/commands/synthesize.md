---
description: Pull relevant notes on a topic and produce a structured synthesis in the chosen format, saved as a type:synthesis note.
---

# /synthesize <topic> --format <brief|essay|memo|freeform>

Produce a structured synthesis on a topic by retrieving relevant notes and reasoning across them. Claude-powered — retrieval is local, synthesis is done by you (the model).

## Preconditions

- `data/index.db` and `data/vectors/` must exist and be non-empty.
- If `--format` is omitted, default to `brief`.

## Formats

| Format | Structure | Length | Use when |
|--------|-----------|--------|----------|
| `brief` | Summary + 3–5 bullets + open questions | ~300 words | Quick reference, status checks |
| `essay` | Intro + thematic sections + conclusion | ~800 words | Explaining a topic to future-self |
| `memo` | To/From/Date header + recommendation + rationale + next steps | ~400 words | Decision support, action-oriented |
| `freeform` | No imposed structure — follow the content | Any | Creative, exploratory, or hybrid topics |

## Step-by-step

### 1. Retrieve relevant notes

Run hybrid search for the topic:

```bash
python scripts/search.py "<topic>" -k 10 --mode hybrid
```

Filter to hits with `score >= 0.15`. Cap at 8 notes. If fewer than 2 notes are relevant, tell the user the topic is under-represented and suggest ingesting more content first.

### 2. Load note bodies

Read each qualifying note file at `notes/{id}.md`. Extract body (everything after the second `---`). You now have the full text of each source.

### 3. Synthesize in the requested format

Write the synthesis using the retrieved notes as the only knowledge source. Rules:
- Cite sources inline as `[Note Title](notes/{id}.md)`.
- Do NOT add information from training data beyond light framing. If you supplement, mark it as "(general knowledge, not from notes)".
- If notes contradict each other, surface the contradiction rather than silently resolving it.
- If the topic spans notes in different domains, note the cross-domain nature explicitly.
- End every format with an **Open Questions** section listing what the notes don't answer.

#### brief template
```
## <Topic>

<2–3 sentence summary of what the notes say about this topic.>

- <Key point 1 with inline citation>
- <Key point 2>
- ...

## Open Questions
- <What's missing or unresolved>
```

#### essay template
```
# <Topic>

<Introductory paragraph framing the topic and why it matters.>

## <Thematic section 1>
<prose>

## <Thematic section 2>
<prose>

## Synthesis
<What the notes, taken together, reveal that no single note says alone.>

## Open Questions
<What remains unresolved or under-evidenced.>
```

#### memo template
```
**To:** <your future self or a named reader>
**From:** Second Brain synthesis
**Date:** <today>
**Re:** <Topic>

## Recommendation
<The single clearest recommendation the notes support.>

## Rationale
<Why — grounded in the notes.>

## Risks / Caveats
<What could make the recommendation wrong.>

## Next Steps
<Concrete actions.>

## Sources
<Note links>
```

#### freeform
No template — follow the content. Prefer clarity over structure.

### 4. Save as a synthesis note

Generate a note ID: `YYYY-MM-DD-synthesis-<slug-of-topic>` (today's date).

Write to `notes/{id}.md`:

```yaml
---
id: {id}
title: Synthesis — <topic>
source:
  type: original
  url: null
  ingested_at: <ISO timestamp>
type: synthesis
domain: <most relevant domain from seed list>
tags: [synthesis, <topic-tags>]
key_concepts: [<2–4 noun phrases>]
revision_history:
  - YYYY-MM-DD: created by /synthesize
---
```

Body: the synthesis output.

Tell the user to run:
```bash
python scripts/index_note.py notes/{id}.md
```

### 5. Confirm and commit

After the user confirms the output looks good:

```bash
git add notes/{id}.md data/index.db
git commit -m "Synthesis: /synthesize \"<topic>\" (<format>)"
```

## Quota discipline

- Retrieval is local — no Claude tokens.
- Synthesis is one Claude call (this session).
- If the topic returns 8 large notes, warn the user that context will be heavy and offer to narrow the topic or reduce to top 4 notes.
- Do NOT synthesize the same topic twice without user confirmation — check `notes/` for existing `type: synthesis` notes on the topic first.
