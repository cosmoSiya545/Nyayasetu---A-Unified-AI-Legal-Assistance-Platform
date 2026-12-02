r"""
BERTScore evaluation: how close is each answer to the OFFICIAL text it cites?
(Reference = the full cited chunk from the Act, so this measures source fidelity,
not agreement with a human-written gold answer. State it that way in the report.)

Setup once:  ..\venv\Scripts\python.exe -m pip install bert-score
Run (model service up), from final_build\src:
    ..\venv\Scripts\python.exe evaluate_bertscore.py
Writes bertscore_results.csv and prints mean precision/recall/F1.
"""
import csv, json, os, time, urllib.request
from config import MODELS_DIR
from evaluate_api import QUESTIONS            # the same 14 English questions as the main evaluation
from evaluate_extended import A               # plus the 12 rephrased ones

URL = "http://127.0.0.1:8001"

def call(q):
    req = urllib.request.Request(URL + "/query",
        data=json.dumps({"question": q, "language": "en"}).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read().decode())

def main():
    from bert_score import score
    chunks = [json.loads(l) for l in open(os.path.join(MODELS_DIR, "chunk_metadata.jsonl"), encoding="utf-8")]
    qs = [q for _, q, lang, *_ in QUESTIONS if lang == "en"] + [q for q, *_ in A]
    cands, refs, kept = [], [], []
    for q in qs:
        d = call(q)
        if not d.get("verification", {}).get("supported") or not d.get("citations"):
            print("skip (refused):", q[:60]); continue
        snip = d["citations"][0]["snippet"][:80]
        ref = next((c["text"] for c in chunks if c["text"].startswith(snip)), None) \
              or d["citations"][0]["snippet"]
        cands.append(d["answer"]); refs.append(ref[:1500]); kept.append(q)
    P, R, F = score(cands, refs, lang="en", verbose=False)
    with open("bertscore_results.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["question", "precision", "recall", "f1"])
        for q, p, r, f1 in zip(kept, P.tolist(), R.tolist(), F.tolist()):
            w.writerow([q, round(p, 3), round(r, 3), round(f1, 3)])
    print(f"\nN={len(kept)}  BERTScore  P={P.mean():.3f}  R={R.mean():.3f}  F1={F.mean():.3f}")

if __name__ == "__main__":
    main()
