"""
Offline regression test of the direct (source-first) routes. Needs NO model loading and NO GPU: it reads
models/chunk_metadata.jsonl, routes each question with the keyword router, and checks that the answer cites the
expected section.  Run (from final_build\\src):   ..\\venv\\Scripts\\python.exe test_routes_offline.py
"""
import json
import os
import sys

import pipeline as P
from config import MODELS_DIR

P._chunk_metadata = [json.loads(line) for line in open(os.path.join(MODELS_DIR, "chunk_metadata.jsonl"), encoding="utf-8")]

# (question, expected domain, text the FIRST citation's section must start with)
CASES = [
    ("Which commission for a claim of 1.5 crore?", "consumer", "34."),
    ("How do I file an RTI application?", "rti", "3."),
    ("What is the fee for filing an RTI?", "rti", "3. Application Fee"),
    ("What can I do if the PIO does not reply within 30 days?", "rti", "7."),
    ("What information is exempt from disclosure under the RTI Act?", "rti", "8."),
    ("Who is the first appellate authority under RTI?", "rti", "19."),
    ("What is the time limit for a second appeal to the Information Commission?", "rti", "19."),
    ("What is the process of filing an RTI? what about appeals?", "rti", "19."),
    ("Does the RTI Act apply to private companies?", "rti", "2(h)"),
    ("Can I file an RTI against my landlord?", "rti", "2(h)"),
    ("What is the penalty on a PIO for refusing to give information?", "rti", "20."),
    ("Do I have to give a reason for asking information under RTI?", "rti", "6."),
    ("How many days does a public authority get to reply to an RTI request?", "rti", "7."),
    ("Can a landlord evict a tenant without notice?", "tenant", "15."),
    ("My landlord suddenly increased the rent. Is that allowed?", "tenant", "10."),
    ("Must a rent agreement be registered in Maharashtra?", "tenant", "55."),
    ("Can my landlord cut off water and electricity?", "tenant", "29."),
    ("Landlord stopped water supply", "tenant", "29."),
    ("My landlord won't return my security deposit. What can I do?", "tenant", "56."),
    ("Can a landlord enter my flat without permission?", "tenant", "28."),
    ("Landlord comes in without telling me", "tenant", "28."),
    ("What are the grounds for eviction under the Maharashtra Rent Control Act?", "tenant", "16."),
    ("Can I sublet my rented flat?", "tenant", "26."),
    ("When can a landlord recover possession after a licence ends?", "tenant", "24."),
    ("What is the time limit to file a consumer complaint?", "consumer", "69."),
    ("Where can I file a complaint about a defective product?", "consumer", "35."),
    ("Which Commission hears a complaint for goods worth Rs 30 lakh?", "consumer", "34."),
    ("What is an unfair trade practice?", "consumer", "2(47)"),
    ("Is a misleading advertisement punishable under the Consumer Protection Act?", "consumer", "89."),
    ("Is a false ad punishable?", "consumer", "89."),
    ("What is product liability?", "consumer", "83."),
    ("Who must set up an Internal Complaints Committee?", "harassment", "4."),
    ("How do I file a sexual harassment complaint at work?", "harassment", "9."),
    ("What counts as sexual harassment under the POSH Act?", "harassment", "2(n)"),
    ("Where can I complain if my company has fewer than 10 employees?", "harassment", "6."),
    ("My employer has 5 employees, where do I complain?", "harassment", "6."),
    ("What is the penalty if an employer does not constitute an Internal Committee?", "harassment", "26."),
    ("Is the complainant's identity kept confidential under the POSH Act?", "harassment", "16."),
    ("Will my name be public if I complain of harassment?", "harassment", "16."),
    ("Can a POSH complaint be settled through conciliation?", "harassment", "10."),
]
# These must NOT be answered directly (they go to retrieval + refusal)
NOT_DIRECT = ["What is the capital of France?", "How do I file my income tax return?", "How do I get bail in a murder case?",
              "Write me a poem about the monsoon", "hi", "asdfgh qwerty"]

fails = 0
for question, domain, section in CASES:
    d = P._keyword_hit(question) or "general_rights"
    state = {"query_en": question, "domain": d, "complexity": "simple", "language": "en"}
    result = P._stage_direct(state) if d in ("rti", "tenant", "consumer", "harassment") else None
    ok = bool(result) and d == domain and result["citations"][0]["section"].startswith(section)
    fails += (not ok)
    got = result["citations"][0]["section"][:40] if result else "NO DIRECT ANSWER"
    print(("PASS" if ok else "FAIL"), f"[{d}] {question}  ->  {got}")
for question in NOT_DIRECT:
    d = P._keyword_hit(question) or "general_rights"
    state = {"query_en": question, "domain": d, "complexity": "simple", "language": "en"}
    result = P._stage_direct(state) if d in ("rti", "tenant", "consumer", "harassment") else None
    ok = result is None
    fails += (not ok)
    print(("PASS" if ok else "FAIL"), f"[{d}] (must not be direct) {question}")
print(f"\n{len(CASES) + len(NOT_DIRECT) - fails}/{len(CASES) + len(NOT_DIRECT)} passed")
sys.exit(1 if fails else 0)
