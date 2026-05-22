import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from embed import get_collection

coll = get_collection()
all_ids = coll.get()["ids"]
print(f"Notes in ChromaDB: {len(all_ids)}")
for nid in all_ids:
    print(f"  {nid}")

print()
for note_id in all_ids:
    res = coll.get(ids=[note_id], include=["embeddings"])
    vec = res["embeddings"][0]
    hits = coll.query(query_embeddings=[vec], n_results=len(all_ids), include=["distances"])
    print(f"{note_id}:")
    for oid, dist in zip(hits["ids"][0], hits["distances"][0]):
        if oid != note_id:
            sim = 1.0 - (dist / 2.0)
            print(f"  {oid[:50]:50s}  dist={dist:.4f}  sim={sim:.4f}")
    print()
