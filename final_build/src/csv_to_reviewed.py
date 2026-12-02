"""
Converts your reviewed CSV back into the JSONL format
train_domain_classifier.py expects. Run this AFTER you've gone
through domain_examples_TO_REVIEW.csv and set keep=0 on rows to drop.

Run: python src/csv_to_reviewed.py
"""
import csv
import json
import os
from config import RAW_DIR


def main():
    csv_path = os.path.join(RAW_DIR, "domain_examples_TO_REVIEW.csv")
    out_path = os.path.join(RAW_DIR, "domain_examples_REVIEWED.jsonl")

    kept = 0
    dropped = 0
    domain_counts = {}

    with open(csv_path, encoding="utf-8") as f, open(out_path, "w", encoding="utf-8") as out:
        reader = csv.DictReader(f)
        for row in reader:
            keep_val = row["keep (1/0)"].strip()
            if keep_val != "1":
                dropped += 1
                continue
            record = {
                "question": row["question"].strip(),
                "domain": row["domain"].strip(),
                "complexity": row["complexity"].strip(),
            }
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
            kept += 1
            domain_counts[record["domain"]] = domain_counts.get(record["domain"], 0) + 1

    print(f"Kept {kept} rows, dropped {dropped} rows")
    print("Final counts per domain:")
    for d, n in domain_counts.items():
        print(f"  {d}: {n}")
    print(f"\nSaved to {out_path}")
    print("Ready for: python src/train_domain_classifier.py")


if __name__ == "__main__":
    main()
