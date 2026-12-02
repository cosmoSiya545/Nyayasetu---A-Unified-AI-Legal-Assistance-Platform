r"""
NyayaSetu evaluation sheet generator.
Calls the running API (POST /query) for a fixed question set and writes
evaluation_results.csv: question, expected provision, returned section,
verification, response time, PASS/FAIL.

Usage (server must already be running):
    ..\venv\Scripts\python.exe evaluate_api.py
    ..\venv\Scripts\python.exe evaluate_api.py --url http://127.0.0.1:8001 --skip-hindi
Uses only the standard library.
"""
import argparse, csv, json, re, time, urllib.request

# (expected domain, question, language, expected section number, expected provision)
QUESTIONS = [
    ("rti", "How long does a PIO have to respond to an RTI request?", "en", "7", "RTI Act s.7 - 30 days / 48 hours"),
    ("rti", "Who can file an RTI application?", "en", "3", "RTI Act s.3 and s.6"),
    ("rti", "What are the exemptions under RTI?", "en", "8", "RTI Act s.8"),
    ("rti", "How do I file an RTI appeal?", "en", "19", "RTI Act s.19"),
    ("rti", "What is the penalty if a PIO fails to give information?", "en", "20", "RTI Act s.20"),
    ("tenant", "Is it mandatory to register a rent agreement in Maharashtra?", "en", "55", "Maharashtra Rent Control Act s.55"),
    ("tenant", "Who is responsible for registration of the rent agreement?", "en", "55", "Maharashtra Rent Control Act s.55(2)"),
    ("tenant", "Can my landlord evict me if I pay rent regularly?", "en", "15", "Maharashtra Rent Control Act s.15"),
    ("tenant", "What happens when a leave and licence expires?", "en", "24", "Maharashtra Rent Control Act s.24"),
    ("consumer", "How do I file a complaint about a defective product?", "en", "35", "Consumer Protection Act s.35"),
    ("consumer", "What is the time limit to file a consumer complaint?", "en", "69", "Consumer Protection Act s.69"),
    ("harassment", "How do I file a sexual harassment complaint at work?", "en", "9", "POSH Act s.9"),
    ("harassment", "What is the Internal Committee under POSH?", "en", "4", "POSH Act s.4"),
    ("harassment", "What is the Local Committee under POSH?", "en", "6", "POSH Act s.6"),
    ("tenant", "क्या महाराष्ट्र में किराया समझौते (rent agreement) का पंजीकरण अनिवार्य है?", "hi", "55", "Maharashtra Rent Control Act s.55 (Hindi)"),
]

def call(url, question, language):
    body = json.dumps({"question": question, "language": language}).encode("utf-8")
    req = urllib.request.Request(url.rstrip("/") + "/query", data=body,
                                 headers={"Content-Type": "application/json"})
    start = time.time()
    with urllib.request.urlopen(req, timeout=600) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data, time.time() - start

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8001")
    ap.add_argument("--out", default="evaluation_results.csv")
    ap.add_argument("--skip-hindi", action="store_true")
    args = ap.parse_args()
    rows, passed, total = [], 0, 0
    for i, (domain, q, lang, num, provision) in enumerate(QUESTIONS, 1):
        if lang != "en" and args.skip_hindi:
            continue
        total += 1
        try:
            data, secs = call(args.url, q, lang)
            sections = [c.get("section", "") for c in data.get("citations", [])]
            ver = data.get("verification", {})
            hit = any(re.match(rf"\s*{num}[.\s,(]", s) for s in sections)
            ok = bool(ver.get("supported")) and hit
            result = "PASS" if ok else "FAIL"
            row = [i, domain, q, lang, provision, data.get("domain", ""),
                   " || ".join(s[:60] for s in sections), ver.get("label", ""),
                   ver.get("supported", ""), round(secs, 2), result, ""]
        except Exception as error:
            result = "ERROR"
            row = [i, domain, q, lang, provision, "", "", str(error)[:80], "", "", result, ""]
        passed += result == "PASS"
        rows.append(row)
        print(f"{result:5} {i:2}. {q[:70]}")
    with open(args.out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["id", "domain_expected", "question", "language", "expected_provision",
                    "returned_domain", "returned_sections", "verification_label", "supported",
                    "response_seconds", "result", "answer_correct_(manual_check)"])
        w.writerows(rows)
    print(f"\n{passed}/{total} passed -> {args.out}")

if __name__ == "__main__":
    main()
