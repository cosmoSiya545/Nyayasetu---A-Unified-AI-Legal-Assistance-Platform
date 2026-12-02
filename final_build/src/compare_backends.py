"""Check that ChromaDB retrieval matches FAISS retrieval (evidence for the report).

For each question: top-5 in-domain chunks by semantic rank from FAISS vs ChromaDB, and their overlap.
Run from final_build\\src after build_chroma.py:   ..\\venv\\Scripts\\python.exe compare_backends.py
"""
import json
import os

import chromadb
import faiss  # noqa
import numpy as np

import pipeline as P

QUESTIONS = [
    ("rti", "How many days does a public authority get to reply to an RTI request?"),
    ("rti", "What information can be refused under the RTI Act?"),
    ("rti", "What is the process of filing an RTI?"),
    ("rti", "How do I file a first appeal under the RTI Act?"),
    ("tenant", "Can a landlord evict a tenant without notice?"),
    ("tenant", "Must a rent agreement be registered in Maharashtra?"),
    ("tenant", "When can a landlord recover possession after a licence ends?"),
    ("consumer", "What is the time limit to file a consumer complaint?"),
    ("consumer", "Where can I file a complaint about a defective product?"),
    ("harassment", "Where can a harassment complaint be made in a small workplace?"),
    ("harassment", "Who must set up an Internal Complaints Committee?"),
]

if __name__ == "__main__":
    models = P.MODELS_DIR
    P._chunk_metadata = [json.loads(l) for l in open(os.path.join(models, "chunk_metadata.jsonl"), encoding="utf-8")]
    P._embed_tokenizer = P.AutoTokenizer.from_pretrained(P.EMBEDDING_MODEL)
    P._embed_model = P.AutoModel.from_pretrained(P.EMBEDDING_MODEL).to(P.DEVICE).eval()
    P._faiss_index = faiss.read_index(os.path.join(models, "legal_faiss.index"))
    col = chromadb.PersistentClient(path=os.path.join(models, "chroma_db")).get_collection("nyayasetu_chunks")

    def top(ranking, domain, k=5):
        idx = [i for i, c in enumerate(P._chunk_metadata) if c.get("domain") == domain]
        return sorted(idx, key=lambda i: ranking[i])[:k]

    total = same_top1 = 0
    overlaps = []
    for domain, q in QUESTIONS:
        v = P._embed_text(q).reshape(1, -1).astype("float32")
        P._chroma = None
        f = top(P._dense_ranking(v, domain), domain)
        P._chroma = col
        c = top(P._dense_ranking(v, domain), domain)
        ov = len(set(f) & set(c))
        overlaps.append(ov)
        same_top1 += f[0] == c[0]
        total += 1
        print(f"{ov}/5 overlap | top1 {'same' if f[0] == c[0] else 'DIFF'} | {q}")
    print(f"\nMean top-5 overlap: {np.mean(overlaps):.2f}/5   Same top-1: {same_top1}/{total}")
