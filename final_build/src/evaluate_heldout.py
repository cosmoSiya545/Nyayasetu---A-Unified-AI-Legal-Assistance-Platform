r"""
HELD-OUT evaluation: 16 questions written AFTER the routing was tuned, never run against it.
Report this number (with its failures) as the honest generalisation figure.
Run from final_build\src with the model service up (put evaluate_extended.py in the same folder):
    ..\venv\Scripts\python.exe evaluate_heldout.py
"""
import evaluate_extended as E

E.A = [
 ("Does the law require me to register my flat rental contract?", "55", "MRCA s.55"),
 ("My landlord has asked me to leave next week even though I never miss rent. Is that allowed?", "15", "MRCA s.15"),
 ("Our licence agreement has run out. Can the owner take the flat back?", "24", "MRCA s.24"),
 ("What is the time frame for getting a reply to an RTI query?", "7", "RTI s.7"),
 ("What details about people can the authorities hold back under the RTI Act?", "8", "RTI s.8"),
 ("The first appellate authority also ignored me. What is my next step under RTI?", "19", "RTI s.19"),
 ("Is there a fine for an information officer who gives wrong information?", "20", "RTI s.20"),
 ("Where do I lodge a complaint if an online seller sent me a damaged item?", "35", "CPA s.35"),
 ("What is the period within which a consumer dispute must be raised?", "69", "CPA s.69"),
 ("Does every employer have to set up a committee for harassment complaints?", "4", "POSH s.4"),
 ("Which body takes harassment complaints when the employer has too few staff for a committee?", "6", "POSH s.6"),
 ("What is the deadline to report workplace sexual harassment?", "9", "POSH s.9"),
]
E.B = [
 "What is the penalty for drunk driving?",
 "How can I get a passport quickly?",
 "Is it legal to record a phone call in India?",
 "How do I appeal a High Court judgment?",
]
E.main.__globals__["A"], E.main.__globals__["B"] = E.A, E.B
if __name__ == "__main__":
    import sys
    sys.argv += ["--out", "evaluation_heldout.csv"]
    E.main()
