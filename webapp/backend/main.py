"""Second Brain read-only viewer API.

Reads markdown files from notes/ and queries SQLite. Never calls Claude.
"""
from __future__ import annotations

import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path
from typing import Optional

import frontmatter
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Allow scripts/ to be imported
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "scripts"))

ROOT = Path(__file__).resolve().parent.parent.parent
NOTES_DIR = ROOT / "notes"
DB_PATH = ROOT / "data" / "index.db"

app = FastAPI(title="Second Brain API", version="0.1.0")


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"detail": str(exc), "type": type(exc).__name__})


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


def _conn() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise HTTPException(status_code=500, detail=f"Database not found at {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _row_to_note_meta(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "filepath": row["filepath"],
        "source_type": row["source_type"],
        "source_url": row["source_url"],
        "note_type": row["note_type"],
        "domain": row["domain"],
        "tags": json.loads(row["tags_json"]),
        "key_concepts": json.loads(row["concepts_json"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


@app.get("/api/notes")
def list_notes(
    domain: Optional[str] = Query(None),
    tag: Optional[str] = Query(None),
    sort: str = Query("created_desc", pattern="^(created_desc|created_asc|title_asc)$"),
):
    conn = _conn()
    try:
        sql = "SELECT * FROM notes"
        params: list = []
        where: list[str] = []
        if domain:
            where.append("domain = ?")
            params.append(domain)
        if where:
            sql += " WHERE " + " AND ".join(where)
        order = {
            "created_desc": " ORDER BY created_at DESC",
            "created_asc": " ORDER BY created_at ASC",
            "title_asc": " ORDER BY title COLLATE NOCASE ASC",
        }[sort]
        sql += order
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.close()

    notes = [_row_to_note_meta(r) for r in rows]
    if tag:
        notes = [n for n in notes if tag in n["tags"]]
    return {"count": len(notes), "notes": notes}


@app.get("/api/notes/{note_id}")
def get_note(note_id: str):
    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
    finally:
        conn.close()
    if not row:
        raise HTTPException(status_code=404, detail=f"Note not found: {note_id}")

    meta = _row_to_note_meta(row)
    md_path = ROOT / meta["filepath"]
    if not md_path.exists():
        raise HTTPException(status_code=500, detail=f"Markdown file missing: {meta['filepath']}")

    post = frontmatter.load(md_path)
    return {**meta, "body": post.content, "frontmatter": post.metadata}


@app.get("/api/tags")
def list_tags():
    conn = _conn()
    try:
        rows = conn.execute("SELECT tags_json FROM notes").fetchall()
    finally:
        conn.close()
    counter: Counter[str] = Counter()
    for r in rows:
        for t in json.loads(r["tags_json"]):
            counter[t] += 1
    return {
        "tags": [{"name": name, "count": c} for name, c in counter.most_common()]
    }


@app.get("/api/domains")
def list_domains():
    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT domain, COUNT(*) AS c FROM notes GROUP BY domain ORDER BY c DESC"
        ).fetchall()
    finally:
        conn.close()
    return {"domains": [{"name": r["domain"], "count": r["c"]} for r in rows]}


@app.get("/api/search")
def search_notes(
    q: str = Query(..., min_length=1),
    k: int = Query(10, ge=1, le=50),
    mode: str = Query("hybrid", pattern="^(hybrid|semantic|fts)$"),
):
    """Non-LLM keyword + semantic search. Never calls Claude."""
    try:
        from search import hybrid_search, semantic_search, fts_search, hydrate_titles
    except ImportError as e:
        raise HTTPException(status_code=500, detail=f"search module not available: {e}")

    try:
        if mode == "semantic":
            hits = semantic_search(q, k)
            hydrate_titles(hits, DB_PATH)
        elif mode == "fts":
            hits = fts_search(q, k, DB_PATH)
        else:
            try:
                hits = hybrid_search(q, k, DB_PATH)
            except Exception as sem_err:
                # Semantic search failed — fall back to FTS only
                hits = fts_search(q, k, DB_PATH)
                hits = [dict(h, _warning=f"semantic unavailable: {sem_err}") for h in hits]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"{type(e).__name__}: {e}")

    # Enrich hits with domain + tags from SQLite
    if hits:
        conn = _conn()
        try:
            ids = [h["id"] for h in hits]
            placeholders = ",".join("?" * len(ids))
            rows = conn.execute(
                f"SELECT id, title, domain, tags_json, created_at FROM notes WHERE id IN ({placeholders})", ids
            ).fetchall()
            meta_map = {r["id"]: r for r in rows}
        finally:
            conn.close()
        for h in hits:
            row = meta_map.get(h["id"])
            if row:
                h["title"] = row["title"]
                h["domain"] = row["domain"]
                h["tags"] = json.loads(row["tags_json"])
                h["created_at"] = row["created_at"]
            else:
                # Orphaned ChromaDB entry (no SQLite row) — hide it from results
                h["_orphan"] = True
        hits = [h for h in hits if not h.get("_orphan")]

    return {"query": q, "count": len(hits), "results": hits}


@app.get("/api/findings")
def list_findings(
    status: Optional[str] = Query(None, pattern="^(open|resolved)$"),
    kind: Optional[str] = Query(None),
):
    conn = _conn()
    try:
        sql = "SELECT * FROM findings"
        params: list = []
        where: list[str] = []
        if status:
            where.append("status = ?")
            params.append(status)
        if kind:
            where.append("kind = ?")
            params.append(kind)
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY created_at DESC"
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.close()
    return {
        "count": len(rows),
        "findings": [
            {
                "id": r["id"],
                "kind": r["kind"],
                "content": r["content"],
                "related_notes": json.loads(r["related_notes_json"]),
                "status": r["status"],
                "created_at": r["created_at"],
            }
            for r in rows
        ],
    }


@app.get("/api/notes/{note_id}/relationships")
def get_relationships(note_id: str):
    conn = _conn()
    try:
        rows = conn.execute(
            """SELECT r.id, r.note_b, r.type, r.description, r.created_at,
                      n.title AS note_b_title, n.domain AS note_b_domain
               FROM relationships r
               JOIN notes n ON n.id = r.note_b
               WHERE r.note_a = ?
               ORDER BY r.id""",
            (note_id,),
        ).fetchall()
    finally:
        conn.close()
    return {
        "note_id": note_id,
        "count": len(rows),
        "relationships": [
            {
                "id": r["id"],
                "note_b": r["note_b"],
                "note_b_title": r["note_b_title"],
                "note_b_domain": r["note_b_domain"],
                "type": r["type"],
                "description": r["description"],
                "created_at": r["created_at"],
            }
            for r in rows
        ],
    }


@app.get("/api/health")
def health():
    return {"status": "ok", "db_exists": DB_PATH.exists(), "notes_dir": str(NOTES_DIR)}
