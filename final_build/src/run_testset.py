"""Runs the question bank against the running model service and writes testset_results.csv.
Start Terminal 1 first, then from final_build\\src:   ..\\venv\\Scripts\\python.exe run_testset.py
Judging (automatic, so please still read the CSV):
  answer = the reply has at least one citation and is not the 'could not verify' refusal
  refuse = no citations / the refusal text
  PASS when it matches the expectation (and, for 'answer', the domain matches). 'either' always passes.
"""
import csv, json, time, urllib.request
from questions import Q

URL = "http://127.0.0.1:8001/query"

def ask(question, language="en"):
    req = urllib.request.Request(URL, data=json.dumps({"question": question, "language": language}).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read().decode("utf-8"))

def is_hindi(t):
    return sum("ऀ" <= c <= "ॿ" for c in t) > 3

rows, passed = [], 0
for cat, q, dom, exp in Q:
    t0 = time.time()
    try:
        res = ask(q, "hi" if is_hindi(q) else "en")
    except Exception as e:
        res = {"answer": f"ERROR {e}", "citations": [], "domain": "?"}
    secs = time.time() - t0
    cites = res.get("citations") or []
    text = str(res.get("answer", ""))
    got = "answer" if cites and "could not verify" not in text.lower() and "सत्यापित" not in text else "refuse"
    ok = exp == "either" or (got == exp and (exp != "answer" or res.get("domain") == dom))
    passed += ok
    section = (cites[0].get("section") or "")[:50] if cites else ""
    rows.append([cat, q, dom, exp, res.get("domain"), got, "PASS" if ok else "FAIL", section, f"{secs:.1f}", text[:200].replace("\n", " ")])
    print(f"{'PASS' if ok else 'FAIL'}  {cat:9}{got:7}{str(res.get('domain')):11}{q[:70]}  [{secs:.1f}s]")

with open("testset_results.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["category", "question", "expected_domain", "expected", "got_domain", "got", "result", "first_source", "seconds", "answer_start"])
    w.writerows(rows)
print(f"\n{passed}/{len(Q)} as expected. Details: testset_results.csv")
