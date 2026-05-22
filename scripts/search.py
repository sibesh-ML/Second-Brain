"""Hybrid search: ChromaDB semantic + SQLite FTS keyword.

Returns top-k notes with merged scores. Standalone CLI + importable.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path
from typing import List, Optional, TypedDict

from embed import get_collection, get_model

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "data" / "index.db"


class SearchHit(TypedDict):
    id: str
    title: Optional[str]
    score: float
    source: str  # "semantic" | "fts" | "hybrid"
    snippet: Optional[str]


def semantic_search(query: str, k: int) -> List[SearchHit]:
    coll = get_collection()
    count = coll.count()
    if count == 0:
        return []
    vector = get_model().encode(query, normalize_embeddings=True).tolist()
    res = coll.query(query_embeddings=[vector], n_results=min(k, count))
    hits: List[SearchHit] = []
    ids = (res.get("ids") or [[]])[0]
    distances = (res.get("distances") or [[]])[0]
    documents = (res.get("documents") or [[]])[0]
    for i, note_id in enumerate(ids):
        # Cosine distance with normalized embeddings → similarity = 1 - distance
        dist = distances[i] if i < len(distances) else 1.0
        score = max(0.0, 1.0 - dist)
        snippet = (documents[i][:240] + "…") if i < len(documents) and documents[i] else None
        hits.append({
            "id": note_id, "title": None, "score": score,
            "source": "semantic", "snippet": snippet,
        })
    return hits


def fts_search(query: str, k: int, db_path: Path = DEFAULT_DB) -> List[SearchHit]:
    if not db_path.exists():
        return []
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute(
            """
            SELECT id, title, snippet(notes_fts, 2, '[', ']', '…', 12) AS snip, bm25(notes_fts) AS rank
            FROM notes_fts
            WHERE notes_fts MATCH ?
            ORDER BY rank
            LIMIT ?
            """,
            (query, k),
        ).fetchall()
    except sqlite3.OperationalError:
        return []
    finally:
        conn.close()

    hits: List[SearchHit] = []
    for note_id, title, snip, rank in rows:
        # Lower bm25 rank = better. Convert to a [0,1]-ish score.
        score = 1.0 / (1.0 + max(0.0, rank))
        hits.append({
            "id": note_id, "title": title, "score": score,
            "source": "fts", "snippet": snip,
        })
    return hits


def hydrate_titles(hits: List[SearchHit], db_path: Path = DEFAULT_DB) -> None:
    missing = [h["id"] for h in hits if h["title"] is None]
    if not missing or not db_path.exists():
        return
    conn = sqlite3.connect(db_path)
    try:
        placeholders = ",".join("?" * len(missing))
        rows = conn.execute(
            f"SELECT id, title FROM notes WHERE id IN ({placeholders})", missing
        ).fetchall()
        title_map = {nid: t for nid, t in rows}
    finally:
        conn.close()
    for h in hits:
        if h["title"] is None:
            h["title"] = title_map.get(h["id"])


def hybrid_search(query: str, k: int = 10, db_path: Path = DEFAULT_DB) -> List[SearchHit]:
    sem = semantic_search(query, k)
    fts = fts_search(query, k, db_path)

    # Merge by id, summing scores (semantic weighted higher).
    merged: dict[str, SearchHit] = {}
    for h in sem:
        merged[h["id"]] = {**h, "score": h["score"] * 0.6, "source": "semantic"}
    for h in fts:
        if h["id"] in merged:
            merged[h["id"]]["score"] += h["score"] * 0.4
            merged[h["id"]]["source"] = "hybrid"
            if not merged[h["id"]].get("snippet"):
                merged[h["id"]]["snippet"] = h["snippet"]
        else:
            merged[h["id"]] = {**h, "score": h["score"] * 0.4, "source": "fts"}

    results = sorted(merged.values(), key=lambda x: x["score"], reverse=True)[:k]
    hydrate_titles(results, db_path)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Hybrid semantic + FTS search.")
    parser.add_argument("query", help="The search query.")
    parser.add_argument("-k", type=int, default=10, help="Top-k results.")
    parser.add_argument("--mode", choices=["hybrid", "semantic", "fts"], default="hybrid")
    args = parser.parse_args()

    try:
        if args.mode == "semantic":
            results = semantic_search(args.query, args.k)
            hydrate_titles(results)
        elif args.mode == "fts":
            results = fts_search(args.query, args.k)
        else:
            results = hybrid_search(args.query, args.k)
        print(json.dumps(results, ensure_ascii=False, indent=2))
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
