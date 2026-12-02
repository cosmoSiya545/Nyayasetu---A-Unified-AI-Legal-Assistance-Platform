r"""
Copies the verdicts from answer_check_sheet.csv into the 'answer_correct_(manual)' column of
evaluation_results.csv, evaluation_extended.csv and evaluation_heldout.csv, so you review
14 distinct answers instead of ~50 rows. Refused answers are marked 'N/A (refusal)'.
Run in the folder that holds the CSVs:   ..\venv\Scripts\python.exe fill_manual_column.py
"""
import csv, glob
verdict = {}
for r in csv.DictReader(open("answer_check_sheet.csv", encoding="utf-8-sig")):
    v = (r["verdict (auto + AI review; legal-professional review pending)"] or "").strip().upper()
    if v: verdict[r["answer_shown_to_user"].strip()] = v
for name in ["evaluation_results.csv", "evaluation_extended.csv", "evaluation_heldout.csv"]:
    try: rows = list(csv.reader(open(name, encoding="utf-8-sig")))
    except FileNotFoundError: continue
    hdr = rows[0]; ai = hdr.index("answer") if "answer" in hdr else None; mi = hdr.index("answer_correct_(manual)") if "answer_correct_(manual)" in hdr else hdr.index("answer_correct_(manual_check)")
    for r in rows[1:]:
        if len(r) <= mi: continue
        if ai is not None:
            a = r[ai].strip()
            r[mi] = "N/A (refusal)" if a.startswith("I could not verify") else verdict.get(a, "")
    csv.writer(open(name, "w", newline="", encoding="utf-8-sig")).writerows(rows)
    print("updated", name)
