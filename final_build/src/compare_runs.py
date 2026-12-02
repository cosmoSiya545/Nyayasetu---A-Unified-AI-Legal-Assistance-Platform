"""Compares two result CSVs from two machines (smoke_results.csv or fresh_results.csv), matched by question.
    ..\\venv\\Scripts\\python.exe compare_runs.py gpu_laptop\\smoke_results.csv cpu_laptop\\smoke_results.csv
Direct answers must be IDENTICAL on both machines. Answers from the language model may differ in wording: that is expected;
what matters is the same answered/refused outcome and the same sources."""
import csv, sys, difflib

def load(path):
    with open(path, encoding="utf-8-sig") as f:
        rows = {}
        for r in csv.DictReader(f):
            r["_a"] = r.get("full_answer") or r.get("answer_start") or ""
            r["_s"] = r.get("sources") or r.get("first_source") or ""
            r["_d"] = r.get("got_domain") or ""
            rows[r["question"]] = r
        return rows

a, b = load(sys.argv[1]), load(sys.argv[2])
same = diff = 0
for q in a:
    if q not in b:
        print("ONLY IN FIRST :", q[:70]); continue
    x, y = a[q], b[q]
    ratio = difflib.SequenceMatcher(None, x["_a"], y["_a"]).ratio()
    issues = []
    if x["got"] != y["got"]: issues.append(f"outcome {x['got']} vs {y['got']}")
    if x["_d"] != y["_d"]: issues.append(f"domain {x['_d']} vs {y['_d']}")
    if x["_s"] != y["_s"]: issues.append("different sources")
    if ratio < 0.999 and not issues and x["_s"] and not x["_s"].startswith("") : pass
    tag = "SAME " if not issues and ratio >= 0.999 else ("WORDING" if not issues else "DIFFERENT")
    same += tag == "SAME "; diff += tag == "DIFFERENT"
    print(f"{tag:9} text {ratio:4.2f}  {q[:62]}" + ("   <- " + ", ".join(issues) if issues else ""))
for q in b:
    if q not in a: print("ONLY IN SECOND:", q[:70])
print(f"\n{same} identical, {diff} different outcome/domain/sources. WORDING = same outcome and sources, text differs (normal for model-written answers).")
