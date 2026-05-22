"""Detect and store relationships between notes using ChromaDB cosine similarity.

Called automatically by index_note.py after embedding. Idempotent — existing
relationships for note_a are replaced on each run.

Relationship type logic (no LLM):
  - cosine similarity >= 0.45 → related_concept
  - same domain + similarity >= 0.60 → related_concept (noted as same-domain)
  - shared key_concepts (>=2 overlap) → related_concept

All detected relationships are stored as `related_concept` since stronger types
(extends, contradicts) require semantic reasoning. Those can be added later via
/audit or manual curation.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "index.db"

SIMILARITY_THRESHOLD = 0.45
SAME_DOMAIN_THRESHOLD = 0.60
CONCEPT_OVERLAP_MIN = 2


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, detect_types=0)
    conn.row_factory = sqlite3.Row
    return conn


def detect_relationships(note_id: str) -> list[dict]:
    """Find related notes for note_id and write to relationships table.

    Returns list of relationships written.
    """
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    from embed import get_collection

    coll = get_collection()
    count = coll.count()
    if count < 2:
        return []

    # Fetch the target note's embedding
    try:
        result = coll.get(ids=[note_id], include=["embeddings"])
    except Exception:
        return []

    embeddings = result.get("embeddings")
    if embeddings is None or len(embeddings) == 0:
        return []

    target_vec = embeddings[0]

    # Query all other notes by similarity
    n = min(count, 20)  # cap at top-20 candidates
    res = coll.query(
        query_embeddings=[target_vec],
        n_results=n,
        include=["distances"],
    )

    ids = res["ids"][0]
    distances = res["distances"][0]  # cosine distance: 0=identical, 1=orthogonal, 2=opposite

    # Load metadata for domain + concepts comparison
    conn = _conn()
    try:
        all_rows = conn.execute(
            "SELECT id, domain, concepts_json, title FROM notes"
        ).fetchall()
    finally:
        conn.close()

    meta_map = {r["id"]: r for r in all_rows}
    target_meta = meta_map.get(note_id)
    if not target_meta:
        return []

    target_concepts = set(json.loads(target_meta["concepts_json"]))
    target_domain = target_meta["domain"]

    candidates: list[dict] = []
    import os
    _debug = os.environ.get("SB_DEBUG")
    for other_id, dist in zip(ids, distances):
        if other_id == note_id:
            continue
        similarity = 1.0 - (dist / 2.0)  # convert cosine distance → similarity in [0,1]

        other_meta = meta_map.get(other_id)
        if not other_meta:
            if _debug:
                print(f"  [debug] no meta for {other_id}", flush=True)
            continue

        other_concepts = set(json.loads(other_meta["concepts_json"]))
        concept_overlap = len(target_concepts & other_concepts)
        same_domain = target_domain == other_meta["domain"]

        qualifies = False
        description_parts: list[str] = []

        if similarity >= SIMILARITY_THRESHOLD:
            qualifies = True
            description_parts.append(f"similarity {similarity:.2f}")

        if same_domain and similarity >= SAME_DOMAIN_THRESHOLD:
            qualifies = True
            description_parts.append("same domain")

        if concept_overlap >= CONCEPT_OVERLAP_MIN:
            qualifies = True
            shared = list(target_concepts & other_concepts)[:3]
            description_parts.append(f"shared concepts: {', '.join(shared)}")

        if _debug:
            print(f"  [debug] {other_id[:40]} sim={similarity:.3f} qualifies={qualifies}", flush=True)

        if qualifies:
            candidates.append({
                "note_b": other_id,
                "note_b_title": other_meta["title"],
                "type": "related_concept",
                "description": "; ".join(description_parts),
                "similarity": similarity,
            })

    if not candidates:
        return []

    now = datetime.now(timezone.utc).isoformat()
    conn = _conn()
    try:
        # Remove stale relationships where this note is note_a
        conn.execute("DELETE FROM relationships WHERE note_a = ?", (note_id,))
        for c in candidates:
            conn.execute(
                """INSERT INTO relationships (note_a, note_b, type, description, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (note_id, c["note_b"], c["type"], c["description"], now),
            )
        conn.commit()
    finally:
        conn.close()

    return candidates


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Detect relationships for a note.")
    parser.add_argument("note_id", help="Note ID (e.g. 2026-05-22-some-note)")
    args = parser.parse_args()
    rels = detect_relationships(args.note_id)
    if rels:
        for r in rels:
            print(f"  → {r['note_b']} ({r['type']}) [{r['description']}]")
    else:
        print("No relationships found.")
