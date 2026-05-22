# LMStudio Fallback — Running Second Brain Without Claude Code

**Purpose:** Detailed design + implementation notes for a fallback reasoning path so the Second Brain keeps working when Claude Code is unavailable — quota exhausted, weekly limit hit, offline, or plan lapsed.

**Status:** Design notes. Not yet built. Build when quota pain is real, not speculatively.

**Last updated:** 2026-05-22

---

## 1. Why this is needed

Second Brain has two kinds of work (see `SYSTEM_DESIGN.md` §4.3):

- **Local compute** — embeddings, vector search, FTS, parsing, relationship detection, the web app. Already free and unlimited. **Not affected by Claude Code availability.**
- **Reasoning** — done today inside an interactive Claude Code session: frontmatter generation on ingest, audit reasoning, synthesis writing, `/ask` answer synthesis.

If Claude Code is unavailable, only the **reasoning** half breaks. Capture, indexing, and retrieval keep working — you just can't generate frontmatter, answers, audits, or syntheses.

The fallback replaces *only the reasoning calls* with a local LLM served by **LM Studio**. Everything else is untouched.

```
            Claude Code available?
                   │
        ┌──────────┴──────────┐
       YES                    NO
        │                      │
   reasoning via          reasoning via
   Claude Code            LM Studio local model
   (interactive)          (scripts/llm_local.py)
        │                      │
        └──────────┬───────────┘
                   ▼
       SAME local pipeline below:
   parse · index_note.py · embed · search · git
```

The local pipeline (`index_note.py`, `embed.py`, `search.py`, parsers) is **identical** on both paths. Only the reasoning step swaps.

---

## 2. Why LM Studio specifically

The user already evaluated LM Studio vs Ollama (see `notes/2026-05-22-local-ai-tooling-lm-studio-ollama-setup.md`). For this fallback either works, but LM Studio is the documented choice here because:

- It ships an **OpenAI-compatible HTTP server** out of the box (`http://localhost:1234/v1`) — no custom client.
- GUI model management — easy to load/swap models, see context window and RAM use.
- The same `chat/completions` schema as the Anthropic-adjacent tooling, so prompt templates port cleanly.

> Ollama is an equally valid backend — it also exposes an OpenAI-compatible endpoint at `http://localhost:11434/v1`. The script in §4 is endpoint-agnostic; only the base URL changes.

---

## 3. LM Studio setup

1. **Install LM Studio** (desktop app).
2. **Download a model.** Recommended for this fallback, in priority order:
   - `Qwen2.5-7B-Instruct` (Q4_K_M) — strong instruction following, good JSON discipline, ~5 GB RAM. Best default.
   - `Llama-3.1-8B-Instruct` (Q4_K_M) — slightly better reasoning, ~6 GB RAM, needs more headroom.
   - `Qwen2.5-14B-Instruct` (Q4_K_M) — best quality if the machine has ≥ 16 GB RAM free.
3. **Start the local server.** In LM Studio: *Developer* tab → *Start Server*. Default endpoint:
   ```
   http://localhost:1234/v1
   ```
4. **Note the served model ID** — LM Studio shows it in the server panel (e.g. `qwen2.5-7b-instruct`). The OpenAI-compatible API needs it as the `model` field.
5. **Set a generous context window** — at least 8192 tokens; audit and synthesize feed multiple note bodies.
6. **Smoke test:**
   ```powershell
   curl http://localhost:1234/v1/models
   ```
   Should return the loaded model in JSON.

---

## 4. The fallback client — `scripts/llm_local.py`

A single thin wrapper. Local reasoning calls go through this so every command behaves consistently.

```python
"""Local LLM reasoning via LM Studio's OpenAI-compatible server.

Fallback for Second Brain reasoning steps when Claude Code is unavailable.
Usage:
    from llm_local import chat
    text = chat(system="...", user="...", json_mode=True)
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request

BASE_URL = os.environ.get("SB_LOCAL_LLM_URL", "http://localhost:1234/v1")
MODEL    = os.environ.get("SB_LOCAL_LLM_MODEL", "qwen2.5-7b-instruct")
TIMEOUT  = int(os.environ.get("SB_LOCAL_LLM_TIMEOUT", "180"))


def chat(system: str, user: str, json_mode: bool = False,
         temperature: float = 0.3, max_tokens: int = 2048) -> str:
    """Single-turn chat completion against the local server."""
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if json_mode:
        # LM Studio honors OpenAI-style response_format for most models.
        payload["response_format"] = {"type": "json_object"}

    req = urllib.request.Request(
        f"{BASE_URL}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        return body["choices"][0]["message"]["content"].strip()
    except urllib.error.URLError as e:
        print(f"ERROR: local LLM unreachable at {BASE_URL} — is LM Studio "
              f"server running? ({e})", file=sys.stderr)
        sys.exit(2)


def health() -> bool:
    """True if the local server answers."""
    try:
        with urllib.request.urlopen(f"{BASE_URL}/models", timeout=5) as resp:
            return resp.status == 200
    except Exception:
        return False


if __name__ == "__main__":
    # quick CLI test: python scripts/llm_local.py "say hi"
    prompt = sys.argv[1] if len(sys.argv) > 1 else "Reply with OK."
    print(chat(system="You are a terse assistant.", user=prompt))
```

Configuration is environment-driven so the model/endpoint can change without code edits:

```powershell
$env:SB_LOCAL_LLM_URL   = "http://localhost:1234/v1"
$env:SB_LOCAL_LLM_MODEL = "qwen2.5-7b-instruct"
```

---

## 5. Mapping each command to the fallback

Each slash command has exactly one reasoning step. The fallback replaces that step with an `llm_local.chat()` call wrapped in a small driver script. The **local pipeline around it does not change**.

### 5.1 `/ingest` → `scripts/fallback_ingest.py`

The reasoning step is: "given parsed `{title, body}`, decide `domain`, `tags`, `key_concepts`."

- For **`aggregator_promotion` `.md` files there is nothing to reason about** — frontmatter is pre-populated. The fallback just runs the existing promotion path mechanically: copy frontmatter, fill `ingested_at`, write to `notes/`, call `index_note.py`, archive. **No LLM needed at all.**
- For `.url` / `.pdf` / `.txt` items, frontmatter must be generated. Use:

```
SYSTEM:
You classify documents for a personal knowledge base. Respond with ONLY a JSON
object, no prose.

USER:
Seed domains (pick exactly one): markets, ai, work, anime, fragrance, music,
gaming, learning, personal, misc

Title: <parsed title>
Body (first 1500 chars): <truncated body>

Return JSON:
{"title": "<cleaned title, strip site names>",
 "domain": "<one seed domain>",
 "tags": ["3-7 lowercase hyphenated tags"],
 "key_concepts": ["2-5 noun phrases"]}
```

Call with `json_mode=True`, parse, validate `domain` is in the seed list (else force `misc`), then write the note and run `index_note.py` exactly as the normal path does.

### 5.2 `/ask` → `scripts/fallback_ask.py`

Retrieval is already local (`search.py`). Only answer synthesis falls back.

```
SYSTEM:
You answer questions strictly from the provided notes. Cite sources inline as
[Title](notes/<id>.md). If the notes don't answer it, say so. Do not invent.

USER:
Question: <question>

NOTES:
--- [<title>] (notes/<id>.md) ---
<body>
--- [<title>] (notes/<id>.md) ---
<body>
...

Write a direct answer (1-3 sentences first), then supporting detail, then a
"Sources" list.
```

`temperature=0.2`. Feed the top 4-6 notes (not 8 — smaller context budget on a 7B model).

### 5.3 `/audit` → `scripts/fallback_audit.py`

Load domain notes locally, then one reasoning call:

```
SYSTEM:
You audit a knowledge base for problems. Respond with ONLY a JSON array.

USER:
Find contradictions, gaps, tensions, and stale claims across these notes.

NOTES:
--- [<title>] (id: <id>) ---
<body>
...

Return JSON array, each item:
{"kind": "contradiction|gap|tension|stale",
 "content": "<1-3 sentence specific, actionable finding>",
 "related_notes": ["<id>", ...]}
```

Parse the array and insert into the `findings` table with the same SQL the normal `/audit` uses. A 7B model is **weaker at cross-note reasoning** — see §6.

### 5.4 `/synthesize` → `scripts/fallback_synthesize.py`

Retrieve with `search.py`, then one call with the format template (brief/essay/memo/freeform) inlined into the system prompt. Write the result as a `type: synthesis` note and run `index_note.py`.

---

## 6. Quality expectations & guardrails

A local 7B model is **not** Claude. Set expectations and add guardrails:

| Risk | Guardrail |
|------|-----------|
| Weaker cross-note reasoning (audit, synthesis) | Mark fallback-generated notes: add `generated_by: lmstudio-fallback` to frontmatter. Re-run with Claude Code later when available. |
| JSON malformed despite `json_mode` | Wrap parsing in try/except; on failure, retry once with "Return ONLY valid JSON." appended; on second failure, log and skip the item (no silent failure). |
| Hallucinated citations in `/ask` | Post-check every `notes/<id>.md` link against the actual retrieved id set; strip any link not in that set. |
| Domain outside seed list | Validate and force `misc` — same as the normal path. |
| Long context truncation on 7B | Cap audit/synthesize at 6 notes and truncate bodies to ~1500 chars each; the normal path's cap is 8-12. |
| Drift from house style | Keep prompt templates in this doc as the single source; don't let each script reinvent them. |

**Quality ranking of fallback output, best to worst:** `/ingest` frontmatter (easy classification) > `/ask` (grounded extraction) > `/synthesize` > `/audit` (hardest — needs genuine cross-note judgement).

**Recommended policy:** treat fallback output as *provisional*. When Claude Code is available again, re-run `/audit` and `/synthesize` for anything generated during the outage. `/ingest` and `/ask` fallback output is usually fine to keep.

---

## 7. Detecting when to fall back

Make it explicit, not automatic-and-silent. Two options:

**Manual (recommended):** the user runs a `fallback_*` script directly instead of the slash command. Clear, intentional, no guessing.

```powershell
python scripts/fallback_ingest.py
python scripts/fallback_ask.py "how do I brew Blue Tokai coffee?"
```

**Assisted:** a tiny `scripts/sb.py` dispatcher that prefers the normal path but, if invoked with `--local`, routes to the fallback after a `llm_local.health()` check:

```powershell
python scripts/sb.py ask --local "how do I brew Blue Tokai coffee?"
```

Either way the fallback never triggers itself — the user decides. This avoids a silent quality drop where notes get written by a weaker model without anyone noticing.

---

## 8. What does NOT change in the fallback

- **Embeddings** — always local `sentence-transformers`, never the LLM. The LM Studio model is for *reasoning text generation only*, never for embeddings.
- **`index_note.py`** — identical. SQLite + FTS + embed + relationship detection.
- **`search.py`** — identical hybrid retrieval.
- **Storage** — markdown still source of truth; same note format; same `git commit` per run.
- **The contract** — Aggregator still drops `.md` files in `inbox/`; the promotion path still needs zero reasoning.
- **The web app** — already LLM-free; unaffected.

The fallback is deliberately narrow: it swaps one model for one step. Everything that made the system robust — local-first storage, idempotent indexing, markdown canonical — carries over unchanged.

---

## 9. Build checklist (when the time comes)

1. [ ] Install LM Studio, download `Qwen2.5-7B-Instruct`, start the server.
2. [ ] Write `scripts/llm_local.py` (§4) and smoke-test with `python scripts/llm_local.py "say OK"`.
3. [ ] Write `scripts/fallback_ingest.py` — promotion path needs no LLM; URL/PDF/text path uses the §5.1 prompt.
4. [ ] Write `scripts/fallback_ask.py` — `search.py` + §5.2 prompt + citation post-check.
5. [ ] Write `scripts/fallback_audit.py` — load domain notes + §5.3 prompt + `findings` insert.
6. [ ] Write `scripts/fallback_synthesize.py` — `search.py` + §5.4 prompt + write synthesis note.
7. [ ] Add `generated_by: lmstudio-fallback` to frontmatter written by any fallback script.
8. [ ] (Optional) `scripts/sb.py` dispatcher with `--local` flag and `health()` gate.
9. [ ] Document the env vars (`SB_LOCAL_LLM_URL`, `SB_LOCAL_LLM_MODEL`) in `CLAUDE.md`.
