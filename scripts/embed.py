"""Embed a note into ChromaDB using a local sentence-transformers model.

Idempotent: skips work if the note ID is already present in the collection.
Collection uses cosine distance so similarity scores are meaningful.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

import chromadb
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parent.parent
VECTOR_DIR = ROOT / "data" / "vectors"
MODEL_NAME = "all-MiniLM-L6-v2"
COLLECTION_NAME = "notes"

_model: Optional[SentenceTransformer] = None
_client: Optional[chromadb.api.ClientAPI] = None


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def get_collection():
    global _client
    if _client is None:
        VECTOR_DIR.mkdir(parents=True, exist_ok=True)
        _client = chromadb.PersistentClient(path=str(VECTOR_DIR))
    try:
        return _client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
    except Exception:
        # Collection exists with incompatible metadata — delete and recreate
        try:
            _client.delete_collection(COLLECTION_NAME)
        except Exception:
            pass
        return _client.create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )


def strip_frontmatter(text: str) -> str:
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            return parts[2].strip()
    return text


def is_embedded(note_id: str) -> bool:
    coll = get_collection()
    existing = coll.get(ids=[note_id])
    return bool(existing and existing.get("ids"))


def embed_note(
    note_id: str,
    body: str,
    metadata: Optional[dict] = None,
    force: bool = False,
) -> bool:
    """Embed a note. Returns True if embedded, False if skipped (already present)."""
    body = strip_frontmatter(body)
    if not force and is_embedded(note_id):
        return False

    coll = get_collection()
    vector = get_model().encode(body, normalize_embeddings=True).tolist()

    if force:
        try:
            coll.delete(ids=[note_id])
        except Exception:
            pass

    add_kwargs = dict(ids=[note_id], embeddings=[vector], documents=[body])
    if metadata:
        add_kwargs["metadatas"] = [metadata]
    coll.add(**add_kwargs)
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Embed a note into ChromaDB.")
    parser.add_argument("--id", required=True, help="Note ID (matches SQLite primary key).")
    parser.add_argument("--body", help="Body text. If omitted, --file is required.")
    parser.add_argument("--file", type=Path, help="Read body from a file.")
    parser.add_argument("--force", action="store_true", help="Re-embed even if present.")
    args = parser.parse_args()

    if not args.body and not args.file:
        print("ERROR: must provide --body or --file", file=sys.stderr)
        sys.exit(2)

    body = args.body if args.body else args.file.read_text(encoding="utf-8")
    try:
        embedded = embed_note(args.id, body, force=args.force)
        print("embedded" if embedded else "skipped (already present)")
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
