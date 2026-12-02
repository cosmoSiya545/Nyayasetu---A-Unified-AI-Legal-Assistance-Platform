"""5-minute smoke test of the running model service (Terminal 1 must be up). From final_build\\src:
    ..\\venv\\Scripts\\python.exe smoke_test.py
Runs 8 questions, prints PASS/FAIL and the time, and writes smoke_results.csv (use compare_runs.py to compare two machines).
The last question uses the language model (slow on CPU: 1 to 3 minutes). Skip it with:  smoke_test.py --no-llm"""
import csv, json, sys, time, urllib.request

URL = "http://127.0.0.1:8001/query"
# (label, question, language, expected_domain, expected 'answer'|'refuse'|'either', max seconds before WARN)
CASES = [
    ("direct RTI",       "What is the fee for filing an RTI?", "en", "rti", "answer", 5),
    ("direct tenant",    "Can I sublet my rented flat?", "en", "tenant", "answer", 5),
    ("direct consumer",  "Which commission for a claim of 1.5 crore?", "en", "consumer", "answer", 5),
    ("direct POSH",      "What is the penalty if an employer does not constitute an Internal Committee?", "en", "harassment", "answer", 5),
    ("Hindi",            "RTI की फीस कितनी है?", "hi", "rti", "answer", 60),
    ("out of scope",     "Who won the cricket match yesterday?", "en", None, "refuse", 10),
    ("RTI appeals","What about appeals under RTI?", "en", "rti", "answer", 5),
    ("LLM path",         "Can my employer fire me without notice?", "en", None, "either", 400),
]
skip_llm = "--no-llm" in sys.argv

def ask(q, lang):
    req = urllib.request.Request(URL, data=json.dumps({"question": q, "language": lang}).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read().decode("utf-8"))

rows, bad = [], 0
for label, q, lang, dom, exp, limit in CASES:
    if skip_llm and label == "LLM path":
        continue
    t0 = time.time()
    try:
        res = ask(q, lang)
    except Exception as e:
        res = {"answer": f"ERROR {e}", "citations": [], "domain": "?"}
    secs = time.time() - t0
    cites = res.get("citations") or []
    text = str(res.get("answer", ""))
    got = "answer" if cites and "could not verify" not in text.lower() and "सत्यापित" not in text else "refuse"
    ok = (exp == "either" or got == exp) and (dom is None or res.get("domain") == dom) and not text.startswith("ERROR")
    slow = secs > limit
    bad += not ok
    print(f"{'PASS' if ok else 'FAIL'}{' (slow)' if slow else ''}  {label:17}{got:7}{str(res.get('domain')):12}{secs:6.1f}s  {q[:50]}")
    rows.append([q, res.get("domain"), got, "; ".join((c.get('section') or '')[:40] for c in cites[:3]), f"{secs:.1f}", text.replace("\n", " ")])

with open("smoke_results.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["question", "got_domain", "got", "sources", "seconds", "full_answer"]); w.writerows(rows)
print("\nSMOKE TEST " + ("PASSED" if not bad else f"FAILED ({bad} problem(s))") + ". Details: smoke_results.csv")
