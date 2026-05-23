"""Initialize the SQLite schema. Idempotent."""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

DEFAULT_DB = Path(__file__).resolve().parent.parent / "data" / "index.db"

SCHEMA = """
-- EXTERNAL CONTRACT: Personal Curator reads notes(domain, note_type, tags_json, source_type)
-- read-only, short-lived connections. Adding columns is safe; renames/drops/type changes
-- are breaking — coordinate with Curator before making non-additive changes to this table.
CREATE TABLE IF NOT EXISTS notes (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  filepath TEXT NOT NULL,
  source_type TEXT NOT NULL,
  source_url TEXT,
  note_type TEXT NOT NULL,
  domain TEXT NOT NULL,
  tags_json TEXT NOT NULL,
  concepts_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE VIRTUAL TABLE IF NOT EXISTS notes_fts USING fts5(
  id UNINDEXED, title, body
);

CREATE TABLE IF NOT EXISTS relationships (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  note_a TEXT NOT NULL,
  note_b TEXT NOT NULL,
  type TEXT NOT NULL,
  description TEXT NOT NULL,
  created_at TEXT NOT NULL,
  FOREIGN KEY (note_a) REFERENCES notes(id),
  FOREIGN KEY (note_b) REFERENCES notes(id)
);

-- EXTERNAL CONTRACT: Personal Curator optionally reads findings(kind, content, related_notes_json)
-- for gap-driven recommendations. Same coordination requirement as notes table above.
CREATE TABLE IF NOT EXISTS findings (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  kind TEXT NOT NULL,
  content TEXT NOT NULL,
  related_notes_json TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'open',
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_notes_domain ON notes(domain);
CREATE INDEX IF NOT EXISTS idx_notes_created ON notes(created_at);
CREATE INDEX IF NOT EXISTS idx_rel_a ON relationships(note_a);
CREATE INDEX IF NOT EXISTS idx_rel_b ON relationships(note_b);
"""


def init_db(db_path: Path = DEFAULT_DB) -> Path:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()
    return db_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initialize Second Brain SQLite schema.")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="Path to SQLite DB file.")
    args = parser.parse_args()
    path = init_db(args.db)
    print(f"Schema initialized at: {path}")
