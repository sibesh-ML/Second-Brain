"""Reindex all notes in notes/ into SQLite + ChromaDB from scratch.

Drops and recreates the ChromaDB collection (fixes distance metric).
Rebuilds FTS from markdown files.
Safe to run repeatedly.
"""
from __future__ import annotations

import shutil
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VECTOR_DIR = ROOT / "data" / "vectors"
DB_PATH = ROOT / "data" / "index.db"
sys.path.insert(0, str(ROOT / "scripts"))


def main():
    notes = sorted((ROOT / "notes").glob("*.md"))
    notes = [n for n in notes if not n.name.startswith(".")]

    if not notes:
        print("No notes found in notes/. Nothing to do.")
        return

    # Drop ChromaDB collection so it's recreated with cosine distance
    if VECTOR_DIR.exists():
        import chromadb
        client = chromadb.PersistentClient(path=str(VECTOR_DIR))
        try:
            client.delete_collection("notes")
            print("Dropped existing ChromaDB collection.")
        except Exception:
            pass

    # Rebuild FTS table from scratch
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM notes_fts")
    conn.commit()
    conn.close()

    from index_note import index_note

    ok, fail = [], []
    for md_path in notes:
        try:
            note_id = index_note(md_path, force=True)
            print(f"  ✓ {note_id}")
            ok.append(note_id)
        except Exception as e:
            print(f"  ✗ {md_path.name}: {e}")
            fail.append(md_path.name)

    print(f"\nDone. {len(ok)} indexed, {len(fail)} failed.")
    if fail:
        for f in fail:
            print(f"  FAILED: {f}")


if __name__ == "__main__":
    main()
