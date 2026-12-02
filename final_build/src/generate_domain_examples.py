"""
Bootstraps labelled example queries for the 3 domains that have no
ready-made question dataset (rti, general_rights, society_law).

Generates BOTH domain AND complexity labels in one pass (saves a
separate labelling step), tagging each question [SIMPLE]/[MEDIUM]/
[COMPLEX] so your domain classifier and complexity classifier can
both be trained from the same reviewed batch later if you want to
unify them.

Run: python src/generate_domain_examples.py
Then run dedupe_candidates.py before reviewing.
"""
import json
import os
import random
import re
from config import PROCESSED_DIR, RAW_DIR
from generate import load_llm

TARGET_PER_DOMAIN = 220  # slightly above 180 target — dedup/review will cull some
DOMAINS_TO_GENERATE = ["rti", "general_rights", "society_law"]


def load_chunks_for_domain(domain):
    path = os.path.join(PROCESSED_DIR, "all_chunks.jsonl")
    chunks = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            if row["domain"] == domain:
                chunks.append(row)
    return chunks


def generate_questions_for_chunk(chunk_text, n=4):
    prompt = f"""Read the following legal text. Write {n} short, realistic questions
an ordinary citizen (not a lawyer) might ask that this text would help answer.
Vary the difficulty: include at least one simple factual question, one
medium question needing some interpretation, and one complex scenario-based
question. Prefix each line with its difficulty tag exactly like this:
[SIMPLE] question text
[MEDIUM] question text
[COMPLEX] question text

Write ONLY the tagged questions, one per line, no extra commentary.

Legal text:
{chunk_text[:800]}

Questions:"""
    from generate import _tokenizer, _model
    inputs = _tokenizer(prompt, return_tensors="pt", truncation=True, max_length=1024).to(_model.device)
    outputs = _model.generate(**inputs, max_new_tokens=180, do_sample=True, temperature=0.7)
    text = _tokenizer.decode(outputs[0], skip_special_tokens=True)
    generated = text[len(prompt):].strip()

    results = []
    for line in generated.split("\n"):
        line = line.strip()
        m = re.match(r"\[(SIMPLE|MEDIUM|COMPLEX)\]\s*(.+)", line, re.IGNORECASE)
        if m:
            complexity = m.group(1).lower()
            question = m.group(2).strip()
            if len(question) > 10:
                results.append((question, complexity))
    return results[:n]


def main():
    print("Loading LLM (needed to generate candidate questions)...")
    load_llm()

    candidates = []
    for domain in DOMAINS_TO_GENERATE:
        chunks = load_chunks_for_domain(domain)
        if not chunks:
            print(f"  [WARNING] No chunks found for domain '{domain}' — ingest that domain's documents first.")
            continue

        random.shuffle(chunks)
        count = 0
        for chunk in chunks:
            if count >= TARGET_PER_DOMAIN:
                break
            qa_pairs = generate_questions_for_chunk(chunk["text"])
            for question, complexity in qa_pairs:
                candidates.append({
                    "question": question,
                    "domain": domain,
                    "complexity": complexity,
                    "source_chunk": chunk["source"],
                })
                count += 1
                if count >= TARGET_PER_DOMAIN:
                    break
        print(f"  {domain}: generated {count} candidate questions")

    out_path = os.path.join(RAW_DIR, "domain_examples_CANDIDATES.jsonl")
    with open(out_path, "w", encoding="utf-8") as f:
        for c in candidates:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    print(f"\nWrote {len(candidates)} CANDIDATE examples to {out_path}")
    print("Next: run dedupe_candidates.py to remove near-duplicates before review.")


if __name__ == "__main__":
    main()
