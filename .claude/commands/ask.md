---
description: Answer a question by retrieving relevant notes via hybrid search, then synthesizing an answer with inline citations.
---

# /ask <question>

Answer a question using the Second Brain's notes as the knowledge base. This command is Claude-powered — retrieval is via local scripts, synthesis is done by you (the model).

## Preconditions

- `data/index.db` and `data/vectors/` must exist and be non-empty.
- The venv must be active.

## Step-by-step

### 1. Retrieve relevant notes

Run hybrid search (semantic + FTS) to find the top-10 most relevant notes:

```bash
python scripts/search.py "<question>" -k 10 --mode hybrid
```

This returns a JSON array of hits with `id`, `title`, `score`, `snippet`.

If the result set is empty, tell the user: "No relevant notes found. Try ingesting more content first."

### 2. Load note bodies

For each hit with `score >= 0.15` (discard lower — they're likely noise):

Read the file at `notes/{id}.md`. Extract the body (everything after the second `---` frontmatter delimiter). You now have the full text of each relevant note.

Cap at 8 notes to stay within context budget. Use the top 8 by score.

### 3. Synthesize an answer

Using the retrieved note bodies as your knowledge base, write a clear, direct answer to the question.

**Format rules:**
- Lead with the direct answer in 1–3 sentences.
- Follow with supporting detail, structured with headers if the answer has multiple facets.
- Cite sources inline using `[Note Title](notes/{id}.md)` markdown links.
- If notes contradict each other, surface the contradiction explicitly rather than silently picking one.
- If the notes are insufficient to answer confidently, say so and describe what's missing.
- Do NOT add information from your training data beyond light framing. The answer must be grounded in the notes. If you supplement with general knowledge, mark it clearly as "(general knowledge, not from notes)".

### 4. Show source list

After the answer, print a **Sources** section:

```
## Sources
- [Title](notes/{id}.md) — score: 0.82
- [Title](notes/{id}.md) — score: 0.61
…
```

### 5. Offer to save as a synthesis note

Ask the user: "Save this as a synthesis note? (y/n)"

If yes:
- Generate a note ID: `YYYY-MM-DD-ask-<slug-of-question>`
- Write a `type: synthesis` note to `notes/` with the answer as the body
- Insert into SQLite and embed via `scripts/embed.py`
- Commit with message: `Synthesis: /ask "<question>"`

If no, stop here.

## Quota discipline

- Retrieval (`scripts/search.py`) never invokes Claude — it's pure local compute.
- Only synthesis (this step) uses Claude tokens.
- If the user runs `/ask` on a broad topic returning many notes, remind them that loading 8+ large notes is token-heavy and offer to narrow the question first.
