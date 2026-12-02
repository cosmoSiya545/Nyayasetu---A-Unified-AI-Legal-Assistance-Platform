"""
Step 3+4 — Embed every chunk with InLegalBERT, build a FAISS dense
index and a BM25 sparse index. Runs on your local GPU.

Run: python src/build_index.py
"""
import json
import os
import pickle
import re
import numpy as np
import torch
import faiss
from transformers import AutoTokenizer, AutoModel
from rank_bm25 import BM25Okapi
from config import PROCESSED_DIR, MODELS_DIR, EMBEDDING_MODEL

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def tokenize_for_bm25(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def load_chunks():
    path = os.path.join(PROCESSED_DIR, "all_chunks.jsonl")
    chunks = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            chunks.append(json.loads(line))
    return chunks


def build_embedder():
    tokenizer = AutoTokenizer.from_pretrained(EMBEDDING_MODEL)
    model = AutoModel.from_pretrained(EMBEDDING_MODEL).to(DEVICE)
    model.eval()

    def embed_texts(texts, batch_size=16):
        vectors = []
        for start in range(0, len(texts), batch_size):
            batch = texts[start:start + batch_size]
            inputs = tokenizer(batch, return_tensors="pt", truncation=True,
                               padding=True, max_length=512).to(DEVICE)
            attention_mask = inputs["attention_mask"].unsqueeze(-1)
            
            with torch.no_grad():
                outputs = model(**inputs)

            pooled = (outputs.last_hidden_state * attention_mask).sum(dim=1)
            pooled = pooled / attention_mask.sum(dim=1).clamp(min=1)
            vectors.append(pooled.cpu().numpy())

        embeddings = np.vstack(vectors).astype("float32")
        faiss.normalize_L2(embeddings)
        return embeddings

    def embed_text(text):
        inputs = tokenizer(text, return_tensors="pt", truncation=True,
                           padding=True, max_length=512).to(DEVICE)
        attention_mask = inputs["attention_mask"].unsqueeze(-1)
        with torch.no_grad():
            outputs = model(**inputs)
        pooled = (outputs.last_hidden_state * attention_mask).sum(dim=1)
        pooled = pooled / attention_mask.sum(dim=1).clamp(min=1)
        vector = pooled.cpu().numpy().astype("float32")
        faiss.normalize_L2(vector)
        return vector[0]

    return embed_text, embed_texts


def main():
    print(f"Using device: {DEVICE}")
    chunks = load_chunks()
    print(f"Loaded {len(chunks)} chunks")

    embed_text, embed_texts = build_embedder()

    print("Generating embeddings (this is the slow step)...")
    embeddings = embed_texts([chunk["text"] for chunk in chunks])

    print("Building FAISS index...")
    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)
    faiss.write_index(index, os.path.join(MODELS_DIR, "legal_faiss.index"))

    print("Building BM25 index...")
    tokenized_corpus = [tokenize_for_bm25(c["text"]) for c in chunks]
    bm25 = BM25Okapi(tokenized_corpus)
    with open(os.path.join(MODELS_DIR, "bm25_index.pkl"), "wb") as f:
        pickle.dump({"bm25": bm25}, f)

    # Save metadata in the SAME order as the FAISS index / BM25 corpus
    with open(os.path.join(MODELS_DIR, "chunk_metadata.jsonl"), "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    print(f"\nDone. Index has {len(chunks)} chunks.")

    # Quick sanity test
    print("\n--- Sanity test ---")
    test_query = "landlord not returning deposit"
    test_vec = embed_text(test_query).reshape(1, -1).astype("float32")
    D, I = index.search(test_vec, 3)
    for i in I[0]:
        print(f"  [{chunks[i]['domain']}] {chunks[i]['text'][:120]}...")


if __name__ == "__main__":
    main()
