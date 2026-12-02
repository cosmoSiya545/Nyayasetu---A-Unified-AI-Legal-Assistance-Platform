"""Build the ChromaDB vector store from the existing index (no re-embedding needed).

Reads models/legal_faiss.index (exact vectors) + models/chunk_metadata.jsonl and writes a persistent
ChromaDB collection to models/chroma_db. Run once from final_build\\src:

    ..\\venv\\Scripts\\python.exe -m pip install chromadb
    ..\\venv\\Scripts\\python.exe build_chroma.py

Use it by starting the model service with:  $env:VECTOR_BACKEND = "chroma"
FAISS stays the default; if Chroma is missing or out of date the service falls back to FAISS.
"""
import json
import os
import sys

import numpy as np

COLLECTION = "nyayasetu_chunks"
HERE = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.environ.get("MODELS_DIR", os.path.join(HERE, "..", "models"))


def write_collection(vectors, chunks, path, batch=2000):
    import chromadb
    client = chromadb.PersistentClient(path=path)
    try:
        client.delete_collection(COLLECTION)
    except Exception:
        pass
    col = client.create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})  # vectors are L2-normalised
    for start in range(0, len(chunks), batch):
        part = slice(start, start + batch)
        col.add(
            ids=[str(i) for i in range(start, min(start + batch, len(chunks)))],
            embeddings=np.asarray(vectors[part], dtype="float32").tolist(),
            metadatas=[{"domain": c.get("domain") or "", "source": c.get("source") or "",
                        "section": str(c.get("section") or "")} for c in chunks[part]],
        )
    return col


if __name__ == "__main__":
    import faiss
    chunks = [json.loads(line) for line in open(os.path.join(MODELS_DIR, "chunk_metadata.jsonl"), encoding="utf-8")]
    index = faiss.read_index(os.path.join(MODELS_DIR, "legal_faiss.index"))
    if index.ntotal != len(chunks):
        sys.exit(f"Index has {index.ntotal} vectors but metadata has {len(chunks)} chunks. Rebuild the index first.")
    vectors = index.reconstruct_n(0, index.ntotal)
    col = write_collection(vectors, chunks, os.path.join(MODELS_DIR, "chroma_db"))
    print(f"ChromaDB collection '{COLLECTION}' written with {col.count()} vectors.")
