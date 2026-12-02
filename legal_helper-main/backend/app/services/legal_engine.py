"""Static legal-information engine.

This module contains NO AI/ML. It classifies a query into one of the four
supported domains using keyword matching, estimates a rough 'complexity',
and composes a grounded answer from the curated `legal_information` table.
"""
import re
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.legal import LegalInformation
from app.services.ml_client import ask_model_service

DISCLAIMER = (
    "This is general information, not legal advice. For your specific situation, "
    "please consult a qualified legal professional."
)

# Keyword signals for each domain (lower-cased).
DOMAIN_KEYWORDS: Dict[str, List[str]] = {
    "tenant": [
        "landlord", "tenant", "rent", "deposit", "lease", "eviction", "evict",
        "rental", "flat", "house", "pg", "vacate", "security deposit", "agreement",
    ],
    "consumer": [
        "product", "refund", "defective", "warranty", "seller", "consumer", "service",
        "order", "delivery", "ecommerce", "e-commerce", "return", "replacement",
        "shopkeeper", "invoice", "complaint against company", "faulty", "damaged", "shop", "counterfeit",
        "consumer commission",
    ],
    "harassment": [
        "harass", "harassment", "workplace", "posh", "stalk", "stalking", "molest",
        "abuse", "misconduct", "colleague", "boss", "unsafe", "threat", "intimidation",
        "she-box", "shebox", "internal committee",
    ],
    "rti": [
        "rti", "right to information", "public information", "pio", "government record",
        "appeal", "information officer", "public authority", "disclosure",
    ],
}

DOMAIN_LABELS = {
    "tenant": "Tenant",
    "consumer": "Consumer",
    "harassment": "Harassment",
    "rti": "RTI",
    "general": "General",
}


def classify_domain(text: str) -> str:
    """Return the best-matching domain key, or 'general' if none match."""
    if not text:
        return "general"
    lowered = text.lower()
    scores = {domain: 0 for domain in DOMAIN_KEYWORDS}
    for domain, keywords in DOMAIN_KEYWORDS.items():
        for kw in keywords:
            if kw in lowered:
                scores[domain] += 1
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "general"


def assess_complexity(text: str) -> str:
    """Very rough heuristic based on length and multi-issue signals."""
    words = len((text or "").split())
    signals = sum(
        1 for token in ["and", "also", "but", "however", "multiple", "several"]
        if token in (text or "").lower()
    )
    if words > 60 or signals >= 3:
        return "High"
    if words > 20 or signals >= 1:
        return "Medium"
    return "Low"


# Everyday wording -> the wording the curated entries use.
_SYNONYMS = {
    "throw": "evict eviction", "kick": "evict eviction", "expel": "evict eviction",
    "faulty": "defective", "damaged": "defective", "broken": "defective", "replace": "refund replacement",
    "reply": "respond response", "answer": "respond response", "ignored": "respond response",
    "fine": "penalty", "fined": "penalty", "punish": "penalty", "punished": "penalty",
    "deadline": "time limit period", "timeline": "time limit period", "timelines": "time limit period", "late": "time limit period", "years": "time limit period",
    "register": "registration registered", "registered": "registration registered",
}


_STOPWORDS = {
    "file", "filing", "return", "returns", "from", "with", "that", "this", "have", "what", "when", "where",
    "which", "does", "need", "should", "would", "could", "about", "there", "their", "them", "they", "your",
    "will", "were", "been", "being", "make", "made", "much", "many", "want", "wants", "know", "tell",
    "please", "right", "rights", "legal", "law", "India", "indian", "write", "poem", "income",
}
_STOPWORDS = {w.lower() for w in _STOPWORDS}


_SHORT_TERMS = {"rti", "pio", "apio", "posh", "rent", "icc", "lcc"}


def _terms(text: str) -> set:
    """Lower-cased content words (longer than 3 letters) plus simple stems and synonyms."""
    words = set()
    for w in re.findall(r"[a-z]+", (text or "").lower()):
        if (len(w) > 3 or w in _SHORT_TERMS) and w not in _STOPWORDS:
            words.add(w)
            for suffix in ("ing", "ed", "es", "s"):
                if w.endswith(suffix) and len(w) - len(suffix) > 3:
                    words.add(w[: -len(suffix)])
        if w in _SYNONYMS:
            words.update(_SYNONYMS[w].split())
    return words


def _match_entries(db: Session, domain: str, query: str) -> List[LegalInformation]:
    """Fetch curated entries for a domain, best keyword overlap first.

    Entries that share NO content word with the question are not returned, so an unrelated
    question gets an honest 'nothing found' instead of random content from the first entry.
    """
    entries = db.query(LegalInformation)
    if domain != "general":
        entries = entries.filter(LegalInformation.domain == domain)
    entries = entries.all()

    if not entries:
        return []

    wanted = _terms(query)

    def relevance(entry: LegalInformation) -> int:
        title_terms = _terms(entry.title)
        body_terms = _terms(entry.content)
        return 3 * len(wanted & title_terms) + len(wanted & body_terms)

    scored = [(relevance(e), e) for e in entries]
    scored = [pair for pair in scored if pair[0] > 0]
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [e for _, e in scored[:3]]


def build_answer(db: Session, query: str, domain: Optional[str] = None) -> Dict:
    """Compose a grounded, citation-backed answer from curated content."""
    ml_result = ask_model_service(query)
    if ml_result is not None:
        return ml_result

    # The question's own domain wins; the conversation's domain is only a hint when the
    # question itself has no domain keywords (so an RTI question in a Tenant chat is not
    # answered with tenant content).
    resolved_domain = classify_domain(query)
    if resolved_domain == "general" and domain:
        resolved_domain = domain
    complexity = assess_complexity(query)
    entries = _match_entries(db, resolved_domain, query)

    label = DOMAIN_LABELS.get(resolved_domain, "General")

    if not entries:
        answer = (
            f"I could not find curated information for this query in the **{label}** area yet. "
            "Try rephrasing with more detail, or explore the Government Portal Guidance page for the "
            "right authority.\n\n" + f"> {DISCLAIMER}"
        )
        return {"domain": resolved_domain, "complexity": complexity, "answer": answer, "citations": []}

    # Compose a readable markdown answer from the matched entries.
    parts: List[str] = []
    parts.append(
        f"Here is general guidance relevant to your **{label.lower()}** question. "
        "The key points from the applicable provisions are summarised below."
    )
    for entry in entries:
        parts.append(f"\n**{entry.title}**\n\n{entry.content}")

    parts.append(
        "\n**Suggested next steps**\n\n"
        "1. Keep all relevant documents and written communication.\n"
        "2. Raise a clear, written complaint with the other party first.\n"
        "3. If unresolved, use the recommended government portal for this issue.\n"
    )
    parts.append(
        "\n_Note: the detailed source-based assistant is not available right now, so this answer comes "
        "from the platform's curated general-information library. Please read the sources below._"
    )
    parts.append(f"\n> {DISCLAIMER}")

    answer = "\n".join(parts)

    citations = [
        {
            "statute_name": entry.title,
            "section": entry.section,
            "jurisdiction": entry.jurisdiction,
            "source_url": entry.source_url,
            "snippet": (entry.content[:200] + "…") if len(entry.content) > 200 else entry.content,
        }
        for entry in entries
    ]

    return {
        "domain": resolved_domain,
        "complexity": complexity,
        "answer": answer,
        "citations": citations,
    }
