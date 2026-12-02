"""
INTEGRATION SNIPPET — paste this into the website's
backend/app/services/legal_engine.py, replacing the placeholder
build_answer() function. Keep the function name and signature
IDENTICAL so conversations.py doesn't need to change at all.

VERIFIED against the actual legal_helper-main codebase:
- build_answer(db, query, domain) -> dict is called from
  backend/app/routes/conversations.py, line ~34
- The dict shape must be exactly: domain, complexity, answer, citations
- citations must be a list of dicts with: statute_name, section,
  jurisdiction, source_url, snippet
- complexity MUST be one of "Low"/"Medium"/"High" (capitalized) —
  confirmed from frontend/src/utils/constants.js's COMPLEXITY_STYLES.
  Any other string renders as an unstyled grey badge instead of the
  colour-coded one.
- domain MUST be one of "tenant"/"consumer"/"harassment"/"rti"/"general"
  — confirmed from backend/app/services/legal_engine.py's own
  DOMAIN_LABELS dict, and from seed.py's seeded legal_domains table.

Steps:
1. Copy this project's src/ folder into the website's backend
   (e.g. backend/app/ml/)
2. At the top of legal_engine.py, add:
       from app.ml.pipeline import init_pipeline, answer_query
       from app.ml.config import DOMAIN_MAP_TO_WEBSITE, COMPLEXITY_MAP_TO_WEBSITE
3. Call init_pipeline() ONCE when the FastAPI app starts up — add this
   to backend/app/main.py's existing @app.on_event("startup") function,
   right after Base.metadata.create_all(bind=engine):
       from app.ml.pipeline import init_pipeline
       init_pipeline(use_fallback_llm=False)
   Do NOT call init_pipeline() per-request — loading the models takes
   roughly a minute; doing that on every chat message would be unusable.
4. Replace build_answer() below with this version.
"""

# from app.ml.pipeline import answer_query
# from app.ml.config import DOMAIN_MAP_TO_WEBSITE, COMPLEXITY_MAP_TO_WEBSITE

def build_answer(db, query: str, domain=None) -> dict:
    """
    Drop-in replacement for the placeholder in legal_engine.py.
    Matches the existing signature and return shape exactly.
    """
    result = answer_query(query, language="en")  # extend with a language param once the frontend passes one

    website_domain = DOMAIN_MAP_TO_WEBSITE.get(result["domain"], "general")
    website_complexity = COMPLEXITY_MAP_TO_WEBSITE.get(result["complexity"], "Medium")

    return {
        "domain": website_domain,
        "complexity": website_complexity,
        "answer": result["answer"],
        "citations": result["citations"],
    }
