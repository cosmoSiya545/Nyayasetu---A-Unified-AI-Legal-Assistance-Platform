"""
Removes near-duplicate generated questions BEFORE human review, so you
don't waste review time reading 5 variations of the same question.
Also exports to CSV for fast spreadsheet-based review (much quicker
than reading raw JSONL line by line).

Run: python src/dedupe_candidates.py
Then open data/raw/domain_examples_TO_REVIEW.csv in Excel/Google Sheets.
"""
import json
import os
import csv
import numpy as np
import torch
from transformers import AutoTokenizer, AutoModel
from config import RAW_DIR, EMBEDDING_MODEL

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
SIMILARITY_THRESHOLD = 0.93  # higher = stricter dedup, keeps more borderline-different questions


def main():
    in_path = os.path.join(RAW_DIR, "domain_examples_CANDIDATES.jsonl")
    candidates = []
    with open(in_path, encoding="utf-8") as f:
        for line in f:
            candidates.append(json.loads(line))
    print(f"Loaded {len(candidates)} candidates")

    tokenizer = AutoTokenizer.from_pretrained(EMBEDDING_MODEL)
    model = AutoModel.from_pretrained(EMBEDDING_MODEL).to(DEVICE)
    model.eval()

    def embed_text(text):
        inputs = tokenizer(text, return_tensors="pt", truncation=True,
                            padding=True, max_length=128).to(DEVICE)
        with torch.no_grad():
            outputs = model(**inputs)
        vec = outputs.last_hidden_state.mean(dim=1).cpu().numpy()[0]
        return vec / np.linalg.norm(vec)

    print("Embedding all candidates (for dedup)...")
    embeddings = np.array([embed_text(c["question"]) for c in candidates])

    print("Removing near-duplicates within each domain...")
    keep_mask = np.ones(len(candidates), dtype=bool)
    by_domain = {}
    for i, c in enumerate(candidates):
        by_domain.setdefault(c["domain"], []).append(i)

    for domain, idxs in by_domain.items():
        for a_pos in range(len(idxs)):
            i = idxs[a_pos]
            if not keep_mask[i]:
                continue
            for b_pos in range(a_pos + 1, len(idxs)):
                j = idxs[b_pos]
                if not keep_mask[j]:
                    continue
                sim = float(np.dot(embeddings[i], embeddings[j]))
                if sim >= SIMILARITY_THRESHOLD:
                    keep_mask[j] = False  # drop the later duplicate

    deduped = [c for i, c in enumerate(candidates) if keep_mask[i]]
    print(f"Kept {len(deduped)} / {len(candidates)} after dedup")
    for domain in by_domain:
        n = sum(1 for c in deduped if c["domain"] == domain)
        print(f"  {domain}: {n} remaining")

    # Export to CSV for fast spreadsheet review
    csv_path = os.path.join(RAW_DIR, "domain_examples_TO_REVIEW.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["keep (1/0)", "question", "domain", "complexity", "source_chunk"])
        for c in deduped:
            writer.writerow([1, c["question"], c["domain"], c["complexity"], c["source_chunk"]])

    print(f"\nExported to {csv_path}")
    print("Open in Excel/Google Sheets. Set 'keep' to 0 for anything that's")
    print("off-topic, nonsensical, or mislabelled. Fix the domain/complexity")
    print("column directly instead of deleting rows that are just mislabelled.")
    print("Then run: python src/csv_to_reviewed.py")


if __name__ == "__main__":
    main()
