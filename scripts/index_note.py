"""Index a note into SQLite (notes + FTS) and ChromaDB in one shot.

Usage:
    python scripts/index_note.py notes/2026-05-21-some-note.md [--force]

Reads frontmatter from the markdown file, inserts into SQLite, updates FTS,
and embeds into ChromaDB. Idempotent by default (INSERT OR REPLACE + embed skip).
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

import frontmatter as fm

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "index.db"


def index_note(md_path: Path, force: bool = False) -> str:
    md_path = Path(md_path).resolve()
    if not md_path.exists():
        raise FileNotFoundError(md_path)

    post = fm.load(md_path)
    meta = post.metadata
    body = post.content.strip()

    note_id = meta.get("id") or md_path.stem
    title = meta.get("title") or note_id
    source = meta.get("source") or {}
    source_type = source.get("type", "text")
    source_url = source.get("url")
    note_type = meta.get("type", "note")
    domain = meta.get("domain", "misc")
    tags = meta.get("tags") or []
    concepts = meta.get("key_concepts") or []
    now = datetime.now(timezone.utc).isoformat()
    created_at = source.get("ingested_at") or now
    filepath = str(md_path.relative_to(ROOT))

    conn = sqlite3.connect(DB_PATH, detect_types=0)
    try:
        conn.execute("""
            INSERT OR REPLACE INTO notes
            (id, title, filepath, source_type, source_url, note_type, domain,
             tags_json, concepts_json, created_at, updated_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """, (
            note_id, title, filepath, source_type, source_url, note_type,
            domain, json.dumps(tags), json.dumps(concepts), created_at, now,
        ))
        conn.execute(
            "INSERT OR REPLACE INTO notes_fts(id, title, body) VALUES (?,?,?)",
            (note_id, title, body),
        )
        conn.commit()
    finally:
        conn.close()

    # Embed (body only — frontmatter already stripped by python-frontmatter)
    sys.path.insert(0, str(ROOT / "scripts"))
    from embed import embed_note
    embed_note(note_id, body, force=force)

    # Detect relationships against all other embedded notes
    from detect_relationships import detect_relationships
    detect_relationships(note_id)

    return note_id


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Index a note into SQLite + ChromaDB.")
    parser.add_argument("path", type=Path, help="Path to the markdown note file.")
    parser.add_argument("--force", action="store_true", help="Re-embed even if already present.")
    args = parser.parse_args()
    try:
        note_id = index_note(args.path, force=args.force)
        print(f"indexed: {note_id}")
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
