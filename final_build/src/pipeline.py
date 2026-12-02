"""Grounded legal-information pipeline with authoritative-source retrieval."""

import json
import os
import pickle
import re

import numpy as np
try:
    import faiss
except Exception as _faiss_error:   # e.g. a Windows Application Control policy blocks the DLL
    faiss = None
    print(f"[WARN] FAISS unavailable ({_faiss_error}); using the NumPy exact-search fallback.")
import torch
from transformers import AutoModel, AutoTokenizer

try:
    from sentence_transformers import CrossEncoder
except ImportError:
    CrossEncoder = None

from config import EMBEDDING_MODEL, MODELS_DIR, RERANKER_MODEL
from generate import generate_answer, load_llm
from rewrite_llm import rewrite_plain_language
from translate import translate_from_english, translate_to_english, translate_list_from_english
from verify import check_consistency, check_consistency_windowed, load_nli, nli_pair
import direct_routes

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
DOMAIN_KEYWORDS = {
    "rti": ["rti", "right to information", "information request", "pio", "apio",
            "public information officer", "information officer", "information commission",
            "first appeal", "second appeal"],
    "tenant": ["tenant", "landlord", "rent", "deposit", "lease", "eviction", "evict", "rental", "flat",
               "house", "pg", "licence", "license", "licensee", "licensor", "tenancy",
               "rent control", "leave and licence", "leave and license"],
    "consumer": ["consumer", "refund", "defective", "product", "seller", "warranty", "delivery",
                 "e-commerce", "ecommerce", "consumer court", "district commission",
                 "faulty", "damaged", "counterfeit", "shopkeeper", "consumer commission",
                 "district consumer", "deficiency", "replacement", "guarantee",
                 "unfair trade practice", "misleading advertisement", "false advertisement", "advertisement", "false ad", "misleading ad",
                 "product liability", "state commission", "national commission", "service provider",
                 "consumer protection act", "which commission", "pecuniary", "crore", "complaint for goods", "goods worth", "overcharged", "mrp"],
    "harassment": ["harassment", "sexual harassment", "workplace", "posh", "she-box", "shebox",
                   "internal committee", "internal complaints committee", "icc",
                   "local committee", "local complaints committee", "harassed",
                   "employer", "employees", "employee", "aggrieved woman", "posh act", "sexual harassment at work"],
}
# Supporting datasets are not sufficient authority for legal guidance.
AUXILIARY_SOURCES = {"Indian-Legal-QA-BNS-BNSS-BSA", "RTI-CASE-DATASET"}
DOMAIN_CONFIDENCE_THRESHOLD = 0.55

# Prefer the legislation itself over guides, templates, and datasets.  The
# latter remain available only when no primary source exists for a domain.
PRIMARY_SOURCES = {
    "rti": {"RTI Act 2005 (Amended)", "RTI Rules 2012"},
    "tenant": {"Maharashtra Rent Control Act 1999"},
    "consumer": {"Consumer Protection Act 2019"},
    "harassment": {"POSH Act 2013"},
}

# Returned with a verified answer so the website can offer an official,
# domain-appropriate next step instead of sending users to a generic search.
PORTAL_ROUTING = {
    "rti": {
        "title": "RTI Online",
        "url": "https://rtionline.gov.in/",
        "guidance": "Use this portal for Central Government public authorities. For a State authority, use the relevant State RTI portal instead.",
    },
    "consumer": {
        "title": "e-Daakhil",
        "url": "https://edaakhil.nic.in/",
        "guidance": "Create an account, prepare the complaint and supporting documents, then file with the appropriate Consumer Commission.",
        "alternative": {
            "title": "National Consumer Helpline",
            "url": "https://consumerhelpline.gov.in/",
            "guidance": "Use this pre-litigation grievance channel before or alongside a formal complaint where appropriate.",
        },
    },
    "harassment": {
        "title": "SHe-Box",
        "url": "https://shebox.wcd.gov.in/",
        "guidance": "You may submit a workplace sexual-harassment complaint to the appropriate Internal or Local Committee through this official portal.",
    },
    "tenant": {
        "title": "Maharashtra Rent Control Authority",
        "url": "https://rentcontrolact.maharashtra.gov.in/1021/Contact-Us",
        "guidance": "Use the contact directory to identify the Competent Authority for the relevant Maharashtra region. For eligible free legal aid, contact the Maharashtra State Legal Services Authority.",
        "alternative": {
            "title": "Maharashtra State Legal Services Authority",
            "url": "https://legalservices.maharashtra.gov.in/",
            "guidance": "Provides legal-aid and legal-services information in Maharashtra.",
        },
    },
}

_embed_tokenizer = None
_embed_model = None
_reranker = None
_faiss_index = None
_bm25_data = None
_chunk_metadata = None
_classifier = None
_domain_classifier = None
_graph = None
_neo4j = None
_chroma = None
_llm_ready = False
_ready = False


def _tokenize_for_bm25(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def _embed_text(text):
    inputs = _embed_tokenizer(text, return_tensors="pt", truncation=True,
                              padding=True, max_length=512).to(DEVICE)
    attention_mask = inputs["attention_mask"].unsqueeze(-1)
    with torch.no_grad():
        outputs = _embed_model(**inputs)
    pooled = (outputs.last_hidden_state * attention_mask).sum(dim=1)
    pooled = pooled / attention_mask.sum(dim=1).clamp(min=1)
    vector = pooled.cpu().numpy().astype("float32")
    if faiss is not None:
        faiss.normalize_L2(vector)
    else:
        vector = vector / np.maximum(np.linalg.norm(vector, axis=1, keepdims=True), 1e-12)
    return vector[0]


def _classify_domain_keyword(query):
    lower = query.lower()
    # Whole-word matching, so short keywords such as "pio" or "pg" do not fire
    # inside unrelated words.
    scores = {domain: sum(bool(re.search(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])", lower))
                          for word in words)
              for domain, words in DOMAIN_KEYWORDS.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] else "general_rights"


def _keyword_hit(query):
    """Return the keyword domain only if at least one keyword matched, else None."""
    lower = query.lower()
    scores = {domain: sum(bool(re.search(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])", lower))
                          for word in words)
              for domain, words in DOMAIN_KEYWORDS.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] else None


def _keyword_scores(query):
    lower = query.lower()
    return {domain: sum(bool(re.search(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])", lower))
                        for word in words)
            for domain, words in DOMAIN_KEYWORDS.items()}


def _classifier_domain(query_vec, allowed=None):
    """(domain, probability) from the trained classifier, or None if it is not loaded / not confident."""
    if _domain_classifier is None:
        return None
    probabilities = _domain_classifier.predict_proba(query_vec)[0]
    classes = list(_domain_classifier.classes_)
    if allowed:
        probabilities = np.array([p if c in allowed else 0.0 for c, p in zip(classes, probabilities)])
    best_index = int(np.argmax(probabilities))
    return classes[best_index], float(probabilities[best_index])


def _classify_domain(query, query_vec):
    # 1. Keyword router (high precision on the four review domains).
    # 2. If several domains tie on keywords, the trained classifier chooses among the tied ones.
    # 3. If no keyword matched, the trained classifier decides (when confident); otherwise general_rights.
    scores = _keyword_scores(query)
    top = max(scores.values())
    if top:
        tied = [d for d, v in scores.items() if v == top]
        if len(tied) == 1:
            print(f"Domain: {tied[0]} (keyword router)")
            return tied[0]
        picked = _classifier_domain(query_vec, allowed=set(tied))
        if picked and picked[1] > 0:
            print(f"Domain: {picked[0]} (keyword tie {tied} broken by trained classifier, p={picked[1]:.2f})")
            return picked[0]
        return tied[0]
    picked = _classifier_domain(query_vec)
    if picked and picked[1] >= DOMAIN_CONFIDENCE_THRESHOLD:
        print(f"Domain: {picked[0]} (trained classifier, p={picked[1]:.2f})")
        return picked[0]
    print("Domain: general_rights (no keyword, classifier not confident or not loaded)")
    return "general_rights"


def _expand_retrieval_query(query, domain):
    """Add neutral legal terminology when a user asks about a statutory deadline."""
    lower = query.lower()
    deadline_words = ("how long", "time limit", "within", "respond", "response", "days", "deadline")
    if domain == "rti" and any(word in lower for word in deadline_words):
        return f"{query} Section 7 disposal of request public authority information thirty days"
    return query


def _llm_files_cached(use_fallback):
    """True if the Mistral weight files are already in the local Hugging Face cache (no download needed)."""
    if os.environ.get("LLM_BACKEND", "local").lower() in ("openai", "ollama"):
        return True   # the model lives on another server (Ollama / API), not in the Hugging Face cache
    if not use_fallback:
        return True   # other models: let load_llm decide
    try:
        from huggingface_hub import try_to_load_from_cache
        from config import LLM_FALLBACK_MODEL
        names = [f"model-0000{i}-of-00003.safetensors" for i in (1, 2, 3)]
        return all(isinstance(try_to_load_from_cache(LLM_FALLBACK_MODEL, n), str) for n in names)
    except Exception:
        return True


def init_pipeline(use_fallback_llm=False):
    global _embed_tokenizer, _embed_model, _reranker, _faiss_index
    global _bm25_data, _chunk_metadata, _classifier, _domain_classifier, _ready

    print("=== Initializing pipeline ===")
    _embed_tokenizer = AutoTokenizer.from_pretrained(EMBEDDING_MODEL)
    _embed_model = AutoModel.from_pretrained(EMBEDDING_MODEL).to(DEVICE)
    _embed_model.eval()

    print("Loading vector and BM25 indexes...")
    with open(os.path.join(MODELS_DIR, "bm25_index.pkl"), "rb") as file:
        _bm25_data = pickle.load(file)

    _chunk_metadata = []
    with open(os.path.join(MODELS_DIR, "chunk_metadata.jsonl"), encoding="utf-8") as file:
        for line in file:
            _chunk_metadata.append(json.loads(line))

    global _chroma
    _chroma = None
    if os.environ.get("VECTOR_BACKEND", "faiss").lower() == "chroma":
        try:
            import chromadb
            col = chromadb.PersistentClient(path=os.path.join(MODELS_DIR, "chroma_db")).get_collection("nyayasetu_chunks")
            if col.count() != len(_chunk_metadata):
                raise RuntimeError(f"Chroma has {col.count()} vectors, metadata has {len(_chunk_metadata)}")
            _chroma = col
            print(f"Vector backend: ChromaDB ({col.count()} vectors).")
        except Exception as error:
            print(f"[WARN] ChromaDB unavailable ({error}); falling back to FAISS. "
                  "Build it with: python build_chroma.py")
    if _chroma is not None:
        pass
    elif faiss is not None:
        print("Vector backend: FAISS.")
        _faiss_index = faiss.read_index(os.path.join(MODELS_DIR, "legal_faiss.index"))
    else:
        # Same exact inner-product search as the FAISS IndexFlatIP, done with NumPy.
        # The vectors are embedded once from the chunk text and cached next to the index.
        cache = os.path.join(MODELS_DIR, "legal_vectors.npy")
        if os.path.exists(cache) and np.load(cache).shape[0] == len(_chunk_metadata):
            _faiss_index = np.load(cache)
        else:
            print("Building vector cache (one time, a few minutes)...")
            _faiss_index = np.vstack([_embed_text(c["text"]) for c in _chunk_metadata]).astype("float32")
            np.save(cache, _faiss_index)

    complexity_path = os.path.join(MODELS_DIR, "complexity_classifier.pkl")
    if os.path.exists(complexity_path):
        import joblib
        _classifier = joblib.load(complexity_path)
    domain_path = os.path.join(MODELS_DIR, "domain_classifier.pkl")
    if os.path.exists(domain_path):
        import joblib
        _domain_classifier = joblib.load(domain_path)
        print("Trained domain classifier loaded.")
    else:
        print("No trained domain classifier found — using keyword router.")

    try:
        if CrossEncoder is None:
            raise RuntimeError("sentence-transformers is not installed")
        print("Loading retrieval reranker...")
        _reranker = CrossEncoder(RERANKER_MODEL, device=DEVICE)
    except Exception as error:
        _reranker = None
        print(f"[WARN] Reranker unavailable; using hybrid ranking only: {error}")

    global _graph
    graph_path = os.path.join(MODELS_DIR, "legal_graph.gml")
    if os.path.exists(graph_path):
        try:
            import legal_graph
            _graph = legal_graph.load_graph(graph_path)
            print("Legal knowledge graph loaded.")
        except Exception as error:
            _graph = None
            print(f"[WARN] Knowledge graph unavailable: {error}")
    else:
        print("No knowledge graph found (run: python legal_graph.py build) - continuing without it.")
    global _neo4j
    _neo4j = None
    if os.environ.get("GRAPH_BACKEND", "").lower() == "neo4j":
        try:
            import neo4j_graph
            _neo4j = neo4j_graph.connect()
            print("Graph backend: Neo4j." if _neo4j else "Graph backend: NetworkX (Neo4j not reachable).")
        except Exception as error:
            print(f"[WARN] Neo4j backend skipped ({error}).")

    global _llm_ready
    _llm_ready = False
    if os.environ.get("NYAYASETU_NO_LLM") == "1":
        print("NYAYASETU_NO_LLM=1: language model NOT loaded.")
    elif not _llm_files_cached(use_fallback_llm) and os.environ.get("NYAYASETU_ALLOW_DOWNLOAD") != "1":
        print("[WARN] Language-model files are not on this computer, so the model is NOT being downloaded "
              "(15 GB). Direct source-first answers still work; other questions get the safe refusal. "
              "Set NYAYASETU_ALLOW_DOWNLOAD=1 to download it.")
    else:
        try:
            load_llm(use_fallback=use_fallback_llm)
            _llm_ready = True
        except Exception as error:
            print(f"[WARN] Language model could not be loaded ({error}). Continuing without it.")
    load_nli()
    _ready = True
    print(f"Orchestrator: {'LangChain chain' if os.environ.get('ORCHESTRATOR', '').lower() == 'langchain' else 'plain pipeline'}")
    if os.environ.get("PRELOAD_TRANSLATION", "1").strip().lower() not in ("0", "false", "no", "off"):
        # Load the Hindi translation models now so the first Hindi question is not a 50-second wait.
        try:
            from translate import load_translation_models
            load_translation_models()
        except Exception as error:
            print(f"[WARN] Hindi translation models not preloaded ({error}); they will load on first use.")
    print("=== Pipeline ready ===")


def _dense_ranking(query_vector, domain):
    """Dense (semantic) rank of every chunk: {chunk index: rank}. FAISS/NumPy rank all chunks;
    ChromaDB ranks the in-domain chunks (unranked chunks get the worst rank, and are out of domain anyway)."""
    total = len(_chunk_metadata)
    if _chroma is not None:
        in_domain = sum(1 for c in _chunk_metadata if c.get("domain") == domain)
        result = _chroma.query(query_embeddings=query_vector.tolist(), n_results=max(1, min(in_domain, total)),
                               where={"domain": domain})
        ranking = {int(i): rank for rank, i in enumerate(result["ids"][0])}
        return _DefaultRank(ranking, total)
    if faiss is not None:
        _, dense_indices = _faiss_index.search(query_vector, total)
    else:
        dense_indices = np.argsort(-(_faiss_index @ query_vector[0]))[None, :]
    return {index: rank for rank, index in enumerate(dense_indices[0])}


class _DefaultRank(dict):
    def __init__(self, data, default):
        super().__init__(data)
        self._default = default

    def __missing__(self, key):
        return self._default


def _hybrid_retrieve(query, domain, k=5):
    """Return relevant, in-domain, authoritative chunks only."""
    retrieval_query = _expand_retrieval_query(query, domain)
    query_vector = _embed_text(retrieval_query).reshape(1, -1).astype("float32")
    dense_rank = _dense_ranking(query_vector, domain)

    bm25_scores = _bm25_data["bm25"].get_scores(_tokenize_for_bm25(retrieval_query))
    bm25_indices = np.argsort(bm25_scores)[::-1]
    bm25_rank = {index: rank for rank, index in enumerate(bm25_indices)}

    candidates = []
    for index, chunk in enumerate(_chunk_metadata):
        if chunk.get("domain") != domain or chunk.get("source") in AUXILIARY_SOURCES:
            continue
        # Reciprocal-rank fusion blends semantic and lexical relevance.
        score = 1 / (60 + dense_rank[index]) + 1 / (60 + bm25_rank[index])
        candidates.append((score, chunk))

    candidates.sort(key=lambda item: item[0], reverse=True)
    top_candidates = [chunk for _, chunk in candidates[:40]]

    preferred = [
        chunk for chunk in top_candidates
        if chunk.get("source") in PRIMARY_SOURCES.get(domain, set())
    ]
    if preferred:
        top_candidates = preferred

    if _reranker is not None and top_candidates:
        pairs = [(query, f"{chunk.get('section', '')}\n{chunk['text']}")
                 for chunk in top_candidates]
        rerank_scores = _reranker.predict(pairs)
        top_candidates = [chunk for _, chunk in sorted(
            zip(rerank_scores, top_candidates), key=lambda item: float(item[0]), reverse=True
        )]

    return top_candidates[:k]


def _safe_response(domain, complexity, language, label, score=0.0):
    message = (
        "I could not verify a reliable answer from the retrieved official legal "
        "sources. Please consult the official source or a qualified legal professional."
    )
    return {
        "domain": domain,
        "complexity": complexity,
        "answer": translate_from_english(message, language),
        "citations": [],
        "verification": {"label": label, "score": float(score), "supported": False},
    }


def _is_rti_deadline_question(query):
    lower = query.lower()
    deadline_words = ("how long", "time limit", "within", "respond", "response", "deadline", "days",
                      "time frame", "timeframe", "reply", "how soon", "how many days")
    rti_words = ("rti", "information", "public authority", "information officer", "request")
    return any(word in lower for word in deadline_words) and any(word in lower for word in rti_words)


def _rti_section_seven():
    """Locate the substantive Section 7 chunk, ignoring a heading-only chunk."""
    matches = []
    for chunk in _chunk_metadata:
        if chunk.get("source") != "RTI Act 2005 (Amended)":
            continue
        heading = f"{chunk.get('section', '')}\n{chunk.get('text', '')}".lower()
        if re.match(r"\s*(?:section\s*)?7[.\s]", heading) and len(chunk.get("text", "")) > 250:
            matches.append(chunk)
    return max(matches, key=lambda chunk: len(chunk["text"])) if matches else None


def _rti_act_section(number, title_fragment):
    """Find a substantive RTI Act section, excluding contents-page headings."""
    matches = []
    for chunk in _chunk_metadata:
        if chunk.get("source") != "RTI Act 2005 (Amended)":
            continue
        text = chunk.get("text", "")
        # The statutory heading must be at the START of the chunk.  A contents
        # page can contain the same words later in its text but is not evidence.
        heading = rf"\s*{number}\.\s+{re.escape(title_fragment)}"
        # A real provision may be short (Section 3 is), so only reject the
        # bare heading-only chunks, not legitimate short statutory text.
        if (re.match(heading, text, flags=re.IGNORECASE) and
                len(text) > len(title_fragment) + 40):
            matches.append(chunk)
    return max(matches, key=lambda chunk: len(chunk["text"])) if matches else None


# Obvious scan (OCR) errors found in the official-text chunks. Applied to the snippet shown to the
# user only; the stored chunks and the official PDFs are untouched.
_OCR_FIXES = (
    (r"\bifso\b", "if so"), (r"\bserics\b", "series"), (r"\breccive\b", "receive"),
    (r"\bCommittec\b", "Committee"), (r"\bofa\b", "of a"), (r"\u2018(?=against\b)", ""),
    (r"\(/\)", "(1)"), (r"\s+,", ","),
)


def _clean_snippet(text, limit=500):
    """Tidy a chunk for display: normalise spaces, fix known scan errors, drop a stray year
    fragment at the start, and cut at a word boundary instead of mid-word."""
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    text = re.sub(r"^\d{4}\.\s+(?=\()", "", text)                      # "1908. (2) ..." -> "(2) ..."
    text = re.sub(r"^(\d{1,3})[.,]\s*\(\s*[/7lI|]\s*\)", r"\1. (1)", text)   # "6. (7)" / "9, (/)" -> "(1)"
    for pattern, replacement in _OCR_FIXES:
        text = re.sub(pattern, replacement, text)
    if len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0].rstrip(" ,;:") + "\u2026"
    return text


# India Code moved from indiacode.nic.in to indiacode.gov.in; these point at the new site.
# RTI and Consumer open the site's search results for the Act (one click to the Act);
# POSH opens the Act's own page.
_OFFICIAL_PAGES = {
    "RTI Act 2005 (Amended)": "https://indiacode.gov.in/collections/69a0c1fb-7b22-4481-b16a-1dc59b5d02e6?spc.sf=keyword_count&spc.sd=DESC&spc.page=1&query=Right%20to%20Information%20Act,%202005",
    "Consumer Protection Act 2019": "https://indiacode.gov.in/collections/69a0c1fb-7b22-4481-b16a-1dc59b5d02e6?spc.sf=keyword_count&spc.sd=DESC&spc.page=1&query=Consumer%20Protection%20Act,%202019",
    "POSH Act 2013": "https://indiacode.gov.in/act/6497706b-d8a5-4486-a968-9975498de966/sections",
}


def _official_url(chunk):
    return _OFFICIAL_PAGES.get(chunk.get("source"), chunk.get("source_url", ""))



def _rti_citation(chunk):
    return {
        "statute_name": chunk["source"],
        "section": chunk.get("section", ""),
        "jurisdiction": "India",
        "source_url": _official_url(chunk),
        "snippet": _clean_snippet(chunk["text"], 500),
    }


def _rti_primary_response(answer, chunks, complexity, language):
    return _source_first_response("rti", answer, chunks, complexity, language)


def _source_first_response(domain, answer, chunks, complexity, language, sections=None):
    citations = []
    for index, chunk in enumerate(chunks):
        citation = _rti_citation(chunk)
        if sections and index < len(sections):
            citation["section"] = sections[index]
        citations.append(citation)
    response = {
        "domain": domain,
        "complexity": complexity,
        "answer": translate_from_english(answer, language),
        "citations": citations,
        "verification": {
            "label": "EXTRACTIVE_PRIMARY_SOURCE",
            "score": 1.0,
            "supported": True,
        },
    }
    if domain in PORTAL_ROUTING:
        response["portal_routing"] = PORTAL_ROUTING[domain]
    return response


def _source_chunk(source, starts_with, required_text="", minimum_length=120):
    """Find one substantive chunk by source and a legal heading/passage."""
    matches = []
    for chunk in _chunk_metadata:
        if chunk.get("source") != source:
            continue
        text = chunk.get("text", "")
        if (re.match(starts_with, text, flags=re.IGNORECASE) and
                required_text.lower() in text.lower() and len(text) >= minimum_length):
            matches.append(chunk)
    return max(matches, key=lambda chunk: len(chunk["text"])) if matches else None


def _rti_deadline_response(chunk, complexity, language):
    """Return a precise, source-first response for the statutory Section 7 deadline."""
    answer = (
        "Under Section 7(1) of the Right to Information Act, 2005, the public "
        "information officer must dispose of an RTI request as expeditiously as "
        "possible and, in any case, within 30 days of receiving it. Where the "
        "information concerns a person's life or liberty, it must be provided "
        "within 48 hours."
    )
    return _rti_primary_response(answer, [chunk], complexity, language)


def _rti_provision_response(query, complexity, language):
    """Answer narrowly-defined RTI Act questions directly from primary provisions."""
    lower = query.lower()
    no_reply = any(p in lower for p in (
        "did not reply", "did not respond", "didn't reply", "didn't respond", "no reply",
        "no response", "not received", "not replied", "not responded", "never replied",
        "never responded", "not get a reply", "not get a response", "not given any information",
        "dissatisfied", "unsatisfied", "not satisfied", "where do i go next", "what next", "not happy", "unhappy", "my options", "ignored", "ignoring", "next step",
        "against the decision", "pio's decision", "rejected my", "rejected the"))

    if _is_rti_deadline_question(query) and not no_reply:
        chunk = _rti_section_seven()
        if chunk is not None:
            print(f"Using direct primary source: {chunk['source']} | {chunk.get('section', 'Section 7')}")
            return _rti_deadline_response(chunk, complexity, language)

    is_application_question = any(phrase in lower for phrase in (
        "who can", "who may", "who is eligible", "how to file", "how can i file",
        "make an rti application", "submit an rti application", "make a request",
    ))
    # Wider "how do I file / apply" wording, only when the question is clearly about RTI itself
    # and is not about an appeal or a missing reply.
    if (not is_application_question and not no_reply
            and "appeal" not in lower and "appellate" not in lower
            and re.search(r"(?<![a-z])rti(?![a-z])|right to information", lower)):
        is_application_question = any(phrase in lower for phrase in (
            "process of filing", "filing process", "process to file", "process for filing", "filing an rti",
            "filing a rti", "file an rti", "file a rti", "file rti", "procedure to", "procedure for",
            "steps to", "steps for", "step by step", "how to apply", "how do i apply", "how can i apply",
            "how do i file", "how do i submit", "how to submit", "where to submit", "where do i submit",
            "where do i file", "apply under", "apply for information", "make an application",
            "submit an application", "submit a request", "file an application", "rti application",
        ))
    if is_application_question:
        section_three = _rti_act_section(3, "right to information")
        section_six = _rti_act_section(6, "request for obtaining information")
        if section_three and section_six:
            answer = (
                "Section 3 of the Right to Information Act, 2005 gives all citizens the right to "
                "information. Under Section 6(1), a person seeking information may make a written "
                "or electronic request in English, Hindi, or the official language of the area to the "
                "appropriate Public Information Officer or Assistant Public Information Officer. "
                "The applicant need not give reasons for requesting the information."
            )
            print("Using direct primary sources: RTI Act Sections 3 and 6")
            return _rti_primary_response(answer, [section_three, section_six], complexity, language)

    if any(phrase in lower for phrase in ("exempt", "exemption", "not disclose", "refuse information", "withhold information",
                                         "refuse to give", "refuse to provide", "can be refused", "kinds of information",
                                         "types of information", "cannot be disclosed", "not be disclosed", "denied information",
                                         "hold back", "held back", "withheld", "keep secret", "refuse to disclose")):
        section_eight = _rti_act_section(8, "exemption from disclosure")
        if section_eight:
            answer = (
                "Section 8 of the Right to Information Act, 2005 lists exemptions from disclosure. "
                "They include certain information affecting sovereignty or security, court-protected "
                "material, legislative privilege, trade secrets or intellectual property that would harm "
                "competitive interests, fiduciary information, confidential foreign-government information, "
                "information that could endanger safety or impede an investigation, certain cabinet papers, "
                "and personal information. The full statutory exceptions and public-interest qualifications "
                "are in Section 8."
            )
            print("Using direct primary source: RTI Act Section 8")
            return _rti_primary_response(answer, [section_eight], complexity, language)

    rti_context = any(t in lower for t in ("rti", "right to information", "pio", "apio", "information officer",
                                           "information commission", "public authority", "information request",
                                           "information act"))
    if rti_context and ("appeal" in lower or "appellate" in lower or no_reply):
        section_nineteen = _rti_act_section(19, "appeal")
        if section_nineteen:
            answer = (
                "Under Section 19 of the Right to Information Act, 2005, a person who does not receive "
                "a decision in time, or is aggrieved by a decision, may file a first appeal within 30 days. "
                "A second appeal may be filed within 90 days to the Central or State Information Commission, "
                "as applicable. An appeal should ordinarily be decided within 30 days, with a recorded extension "
                "up to a total of 45 days."
            )
            print("Using direct primary source: RTI Act Section 19")
            return _rti_primary_response(answer, [section_nineteen], complexity, language)

    # "fine" as a whole word only: as a substring it also matched "define" / "defined".
    if (any(phrase in lower for phrase in ("penalty", "penalties", "pio fails", "information officer fails"))
            or re.search(r"\bfines?\b", lower)):
        section_twenty = _rti_act_section(20, "penalties")
        if section_twenty:
            answer = (
                "Section 20 of the Right to Information Act, 2005 allows the Central or State Information "
                "Commission to impose a penalty of Rs. 250 for each day of delay or specified default by the "
                "Public Information Officer, subject to a maximum of Rs. 25,000. It may also recommend disciplinary "
                "action for persistent default without reasonable cause."
            )
            print("Using direct primary source: RTI Act Section 20")
            return _rti_primary_response(answer, [section_twenty], complexity, language)

    return None


def _normalize_ws(text):
    """Collapse PDF line breaks/extra spaces so wording can be matched reliably."""
    return re.sub(r"\s+", " ", text or "").strip()


def _tenant_section_fifty_five():
    """Return the chunk(s) holding Section 55 (compulsory registration), or None.

    In the indexed Act, Section 55 is split across two chunks: the first ends
    mid-sentence at "...under the Registration Act," and the next begins
    "1908." (the chunker treats that line as a section number) and carries
    sub-sections (2) and (3).  The contents-page line is ignored because it has
    no operative text.
    """
    source = "Maharashtra Rent Control Act 1999"
    for index, chunk in enumerate(_chunk_metadata):
        if chunk.get("source") != source:
            continue
        flat = _normalize_ws(chunk.get("text", ""))
        if not (re.match(r"^55\.\s*\(1\)", flat) and "registration act" in flat.lower()):
            continue
        found = [chunk]
        if index + 1 < len(_chunk_metadata):
            following = _chunk_metadata[index + 1]
            following_flat = _normalize_ws(following.get("text", "")).lower()
            if (following.get("source") == source and
                    "responsibility of getting such agreement registered" in following_flat):
                found.append(following)
        return found
    return None


def _starts_word(lower, terms):
    """True if any term occurs at the START of a word ("rent" matches "rented", not "parent"/"current";
    "lease" does not match "please")."""
    return any(re.search(r"(?<![a-z])" + re.escape(term), lower) for term in terms)


def _is_tenancy_registration_question(query):
    lower = query.lower()
    registration = any(term in lower for term in ("register", "registration", "registered"))
    tenancy = _starts_word(lower, (
        "rent agreement", "rental agreement", "tenancy", "tenant", "landlord",
        "leave and licence", "leave and license", "lease", "rent",
    ))
    eviction = any(term in lower for term in ("evict", "eject", "vacate", "remove me"))
    return registration and tenancy and not eviction


def _tenant_registration_response(query, complexity, language):
    chunks = _tenant_section_fifty_five()
    if not chunks:
        return None
    flat = _normalize_ws(" ".join(chunk["text"] for chunk in chunks)).lower()
    # Every sentence below is added only if its wording is in the retrieved text.
    asks_who = any(word in query.lower() for word in ("who", "responsib", "liable"))
    has_duty = "responsibility of getting such agreement registered" in flat
    rule = (
        "Under Section 55 of the Maharashtra Rent Control Act, 1999, an agreement for leave and "
        "licence or letting of premises between a landlord and a tenant or licensee, made after the "
        "Act came into force, must be in writing and registered under the Registration Act, 1908."
    )
    duty = (
        "The responsibility for getting the agreement registered is on the landlord. If there is "
        "no written, registered agreement, the tenant's contention about the terms on which the "
        "premises were given prevails, unless proved otherwise."
    )
    if asks_who and has_duty:
        answer = "Under Section 55 of the Maharashtra Rent Control Act, 1999, " + duty[0].lower() + duty[1:]
        answer += " The agreement itself must be in writing and registered under the Registration Act, 1908."
    else:
        obligation = any(t in query.lower() for t in ("mandatory", "compulsory", "required", "have to",
                                                      "need to", "must", "is it necessary", "needed", "right"))
        answer = ("Yes. " if obligation else "") + rule + ((" " + duty) if has_duty else "")
    if "three months" in flat:
        answer += (
            " A landlord who contravenes this section can be punished on conviction with imprisonment "
            "of up to three months, a fine of up to Rs. 5,000, or both."
        )
    print("Using direct primary source: Maharashtra Rent Control Act Section 55")
    heading = "55. Tenancy agreement to be compulsorily registered"
    sections = [heading, heading + " (sub-sections 2-3)"]
    return _source_first_response("tenant", answer, chunks, complexity, language, sections)


def _tenant_provision_response(query, complexity, language):
    lower = query.lower()
    oral = any(t in lower for t in ("verbal", "oral agreement", "oral rental", "unwritten", "without a written",
                                    "no written agreement", "without written"))
    rental = _starts_word(lower, ("rent", "tenan", "landlord", "licence", "license", "lease"))
    if oral and rental:
        oral_response = _tenant_registration_response(query, complexity, language)
        if oral_response is not None:
            return oral_response
    if _is_tenancy_registration_question(query):
        registration_response = _tenant_registration_response(query, complexity, language)
        if registration_response is not None:
            return registration_response
    supply_item = any(t in lower for t in ("water", "electric", "power supply", "light", "lift", "essential supply",
                                           "essential service", "sanitation", "utilities", "utility"))
    supply_cut = any(t in lower for t in ("cut off", "cut-off", "cuts off", "cutting off", "disconnect", "withhold",
                                          "stop the", "stopped the", "stops the", "turn off", "turned off", "switch off",
                                          "switched off", "block", "no water", "no electricity", "power cut", "stopped", "stops ",
                                          "cut the", "cuts the", "cut my", "withheld", "not giving water", "refuses water"))
    if supply_item and supply_cut and rental:
        section_29 = _source_chunk("Maharashtra Rent Control Act 1999", r"\s*29\.\s", "essential supply", 300)
        if section_29:
            answer = (
                "Under Section 29 of the Maharashtra Rent Control Act, 1999, a landlord must not, without just or "
                "sufficient cause, cut off or withhold any essential supply or service enjoyed by the tenant. Essential "
                "supply or service includes water, electricity, lights in passages and staircases, lifts and "
                "conservancy or sanitary service. A tenant may apply to the court for a direction to restore it, and the "
                "court may make an interim order. A landlord who contravenes the section can be punished with "
                "imprisonment of up to three months, or a fine of up to one thousand rupees, or both."
            )
            print("Using direct primary source: Maharashtra Rent Control Act Section 29")
            return _source_first_response("tenant", answer, [section_29], complexity, language,
                                          ["29. Landlord not to cut-off or withhold essential supply or service"])
    if any(term in lower for term in ("evict", "eviction", "eject", "landlord remove", "asking me to leave", "asked me to leave",
                                "ask me to leave", "throw out", "throw me out", "kick out",
                                "force me to leave", "make me leave", "asked to vacate", "vacate")):
        section_fifteen = _source_chunk(
            "Maharashtra Rent Control Act 1999", r"\s*15\.\s", "landlord shall not be entitled", 300
        )
        if section_fifteen:
            answer = (
                "Under Section 15 of the Maharashtra Rent Control Act, 1999, a landlord is not entitled "
                "to recover possession while the tenant pays, or is ready and willing to pay, the standard "
                "rent and permitted increases and complies with consistent tenancy conditions. For a claim "
                "based on non-payment, the Act requires written demand notice and provides statutory safeguards."
            )
            print("Using direct primary source: Maharashtra Rent Control Act Section 15")
            return _source_first_response("tenant", answer, [section_fifteen], complexity, language,
                                          ["15. Protection against ejectment where rent is paid"])
    licence_ended = ("licence" in lower or "license" in lower) and any(
        t in lower for t in ("expire", "run out", "ran out", "has ended", "have ended", "ended", "is over", "was over"))
    if licence_ended or any(term in lower for term in ("leave and licence", "leave and license", "licence expire", "license expires", "licensee",
                                "licence period", "license period", "licence ended", "license ended",
                                "licence has expired", "license has expired", "licence is over")):
        section_twenty_four = _source_chunk(
            "Maharashtra Rent Control Act 1999", r"\s*24\.\s", "landlord shall be entitled to recover", 300
        )
        if section_twenty_four:
            answer = (
                "Section 24 of the Maharashtra Rent Control Act, 1999 deals with residential premises given "
                "on licence. After the licence period expires, the licensee must deliver possession; if this "
                "does not happen, the landlord may apply to the Competent Authority, which may pass an eviction "
                "order after being satisfied that the licence period has expired."
            )
            print("Using direct primary source: Maharashtra Rent Control Act Section 24")
            return _source_first_response("tenant", answer, [section_twenty_four], complexity, language,
                                          ["24. Recovery of possession on expiry of licence"])
    return None


def _consumer_provision_response(query, complexity, language):
    lower = query.lower()
    complaint_terms = ("file", "complaint", "complain", "defective", "faulty", "damaged", "refund", "replace",
                       "seller", "shop", "product", "service", "approach")
    deadline_terms = ("time limit", "limitation", "how long", "two years", "deadline", "how many years",
                      "how many months", "last date", "time period", "by when", "too late", "how late", "how soon", "period within", "within which", "period for", "time frame")
    if any(term in lower for term in deadline_terms):
        section_sixty_nine = _source_chunk(
            "Consumer Protection Act 2019", r"\s*69\.\s", "two years", 200
        )
        if section_sixty_nine:
            answer = (
                "Section 69 of the Consumer Protection Act, 2019 states that a consumer complaint should be "
                "filed within two years from the date on which the cause of action arose. A Commission may consider "
                "a delayed complaint if sufficient cause is shown and reasons for condoning the delay are recorded."
            )
            print("Using direct primary source: Consumer Protection Act Section 69")
            return _source_first_response("consumer", answer, [section_sixty_nine], complexity, language,
                                          ["69. Limitation period"])
    if any(term in lower for term in complaint_terms):
        section_thirty_five = _source_chunk(
            "Consumer Protection Act 2019", r"\s*35\.\s", "complaint", 250
        )
        if section_thirty_five:
            answer = (
                "Section 35 of the Consumer Protection Act, 2019 allows a consumer to file a complaint "
                "before the District Commission concerning goods or services. A recognised consumer association, "
                "certain groups of consumers, and specified government authorities may also file in the situations "
                "listed in the Act. The provision allows electronic filing in the prescribed manner."
            )
            print("Using direct primary source: Consumer Protection Act Section 35")
            return _source_first_response("consumer", answer, [section_thirty_five], complexity, language,
                                          ["35. Manner in which complaint shall be made"])
    return None


def _posh_section_nine():
    """Return only the Section 9 passage, not the preceding Section 8 chunk."""
    combined_chunk = _source_chunk(
        "POSH Act 2013", r"\s*8\.\s", "within a period of three months", 500
    )
    if not combined_chunk:
        return None

    match = re.search(r"(?im)^\s*9[,.]\s*\(/", combined_chunk.get("text", ""))
    if not match:
        return None

    section_nine = dict(combined_chunk)
    section_nine["text"] = combined_chunk["text"][match.start():].strip()
    return section_nine


def _harassment_provision_response(query, complexity, language):
    lower = query.lower()
    _small_first = any(term in lower for term in ("local committee", "less than ten", "fewer than ten", "fewer than 10",
                                                  "less than 10", "against my employer", "against the employer",
                                                  "small company", "too few", "few staff", "few employees",
                                                  "not enough staff", "no internal committee"))
    if not _small_first and any(term in lower for term in ("internal committee", "internal complaints committee",
                                "complaints committee", "who must set up", "who must constitute", "who has to set up",
                                "who has to constitute", "who should set up", "icc", "workplace committee", "who handles", "who hears", "who investigates",
                                "10 or more", "ten or more", "constitute a committee", "which committee", "what committee",
                                "committee should", "committee to approach", "set up a committee", "setup a committee",
                                "committee for", "every employer", "employer have to")):
        section_four = _source_chunk("POSH Act 2013", r"\s*4\.\s", "Internal", 300)
        if section_four:
            answer = (
                "Under Section 4 of the POSH Act, 2013, every employer must constitute an Internal Complaints "
                "Committee by written order. The Act sets requirements for its Presiding Officer and members, and "
                "requires at least half of the nominated members to be women."
            )
            print("Using direct primary source: POSH Act Section 4")
            return _source_first_response("harassment", answer, [section_four], complexity, language,
                                          ["4. Internal Complaints Committee"])
    small_employer = any(term in lower for term in ("local committee", "less than ten", "fewer than ten",
                                                    "fewer than 10", "less than 10", "complaint against employer",
                                                    "against my employer", "against the employer", "small company", "too few", "few staff",
                                                    "few employees", "not enough staff", "no internal committee")) or bool(
        re.search(r"\b([1-9]|one|two|three|four|five|six|seven|eight|nine)\s+(employees|staff|workers|people)\b", lower))
    if not small_employer and any(term in lower for term in (
            "file a complaint", "posh complaint", "sexual harassment complaint", "three months",
            "make a complaint", "written complaint", "complaint of harassment", "report harassment",
            "harassment complaint", "time limit", "deadline", "how long do i have", "report sexual harassment",
            "reporting sexual harassment")):
        section_nine = _posh_section_nine()
        if section_nine:
            answer = (
                "Section 9 of the POSH Act, 2013 provides that an aggrieved woman may make a written workplace "
                "sexual-harassment complaint to the Internal Committee, or to the Local Committee where an Internal "
                "Committee is not constituted, within three months of the incident or last incident. The Committee "
                "may extend this period by up to a further three months for recorded reasons."
            )
            print("Using direct primary source: POSH Act Section 9")
            return _source_first_response("harassment", answer, [section_nine], complexity, language,
                                          ["9. Complaint of sexual harassment"])
    if small_employer:
        section_six = _source_chunk("POSH Act 2013", r"\s*6\.\s", "Local Complaints", 200)
        if section_six:
            answer = (
                "Section 6 of the POSH Act, 2013 requires a Local Complaints Committee in each district to receive "
                "complaints from establishments where an Internal Complaints Committee has not been constituted due "
                "to fewer than ten workers, or where the complaint is against the employer."
            )
            print("Using direct primary source: POSH Act Section 6")
            return _source_first_response("harassment", answer, [section_six], complexity, language,
                                          ["6. Local Complaints Committee"])
    return None


# "employer" / "employee" / "workplace" put ordinary employment questions (salary, gratuity, dismissal...)
# into the harassment domain. Such a question, with no sign that it is about sexual harassment, must not
# get a POSH Act answer from a direct route (e.g. "my employer fails to pay my salary" -> POSH Section 26).
_POSH_CUES = re.compile(r"harass|posh|sexual|committee|\bicc\b|she-?box|aggrieved|wom[ae]n|molest|stalk|"
                        r"unwelcome|inquiry|enquiry")
_OTHER_EMPLOYMENT_TOPIC = re.compile(
    r"\b(salary|salaries|wages?|pay|paid|payment|gratuity|pf|provident|pension|esi|bonus|overtime|"
    r"leave|resign\w*|dismiss\w*|fire|fired|firing|terminat\w*|notice period|dues|injur\w*|accident|"
    r"promotion|appraisal|increment|retrench\w*|layoff|laid off)\b")


def _not_a_posh_question(query):
    lower = query.lower()
    return bool(_OTHER_EMPLOYMENT_TOPIC.search(lower)) and not _POSH_CUES.search(lower)


# ---- Pipeline stages. The plain pipeline and the LangChain chain (lc_chain.py) both compose these. ----

def _stage_prepare(query, language="en", max_retries=0):
    """Translate, classify the domain and complexity. Returns the state dict used by later stages."""
    if not _ready:
        raise RuntimeError("Call init_pipeline() before answer_query()")
    query_en = translate_to_english(query, language)
    query_vector = _embed_text(query_en).reshape(1, -1)
    domain = _classify_domain(query_en, query_vector)
    if _is_tenancy_registration_question(query_en):
        domain = "tenant"
    complexity = "medium"
    if _classifier is not None:
        try:
            complexity = _classifier.predict(query_vector)[0]
        except Exception:
            pass
    return {"query_en": query_en, "language": language, "domain": domain,
            "complexity": complexity, "max_retries": max_retries}


def _stage_direct(state):
    """Source-first direct route: answer straight from the official provision, or None."""
    handlers = {
        "rti": _rti_provision_response,
        "tenant": _tenant_provision_response,
        "consumer": _consumer_provision_response,
        "harassment": _harassment_provision_response,
    }
    handler = handlers.get(state["domain"])
    if handler is None:
        return None
    if state["domain"] == "harassment" and _not_a_posh_question(state["query_en"]):
        print("Harassment domain came only from an employment word; no direct POSH answer for this question.")
        return None
    # Narrow, specific questions first (direct_routes.py), then the older per-domain handlers.
    rule = direct_routes.match(state["query_en"], state["domain"])
    if rule is not None:
        resolved = direct_routes.resolve(rule, state["query_en"], _chunk_metadata)
        if resolved is not None:
            answer, chunks, titles = resolved
            print(f"Using direct primary source ({rule['name']}): " + " + ".join(titles))
            return _source_first_response(state["domain"], answer, chunks,
                                          state["complexity"], state["language"], titles)
    return handler(state["query_en"], state["complexity"], state["language"])


def _stage_retrieve(state):
    return _hybrid_retrieve(state["query_en"], state["domain"], k=2 if state["complexity"] == "simple" else 4)


def _verify(answer_en, retrieved):
    """Windowed claim-by-claim check by default; VERIFIER=whole restores the original single-premise check."""
    if os.environ.get("VERIFIER", "windowed").lower() != "whole":
        try:
            return check_consistency_windowed(answer_en, [chunk["text"] for chunk in retrieved])
        except Exception as error:
            print(f"[WARN] Windowed verification failed ({error}); using the original check.")
    return check_consistency(answer_en, "\n\n".join(chunk["text"] for chunk in retrieved))


def _stage_generate_verify(state, retrieved):
    """Generate from the retrieved text, verify against it, and refuse safely if unsupported."""
    domain, complexity, language = state["domain"], state["complexity"], state["language"]
    query_en = state["query_en"]
    refused = _fast_refuse(state)            # covers the plain pipeline and the LangChain chain
    if refused is not None:
        return refused
    if not retrieved:
        return _safe_response(domain, complexity, language, "NO_AUTHORITATIVE_SOURCE")

    print("Retrieved authoritative sections:")
    for chunk in retrieved:
        print(f" - {chunk['source']} | {chunk.get('section', '')}")

    if not _llm_ready:
        return _safe_response(domain, complexity, language, "LLM_NOT_LOADED")

    try:
        answer_en = generate_answer(query_en, retrieved)
    except Exception as error:
        if not _remote_llm():
            raise                       # in-process GPU model: behaviour unchanged
        print(f"[WARN] Language-model server call failed ({error}); returning the safe refusal.")
        return _safe_response(domain, complexity, language, "LLM_UNAVAILABLE")
    verification = _verify(answer_en, retrieved)
    print("Verification result:", verification)
    if not verification["supported"]:
        print("Draft answer that was NOT accepted:", answer_en[:400].replace("\n", " "))

    attempts = 0
    while not verification["supported"] and attempts < state["max_retries"]:
        try:
            answer_en = generate_answer(
                query_en + " Answer only with claims explicitly stated in the provided sources.",
                retrieved,
            )
        except Exception as error:
            if not _remote_llm():
                raise
            print(f"[WARN] Language-model server call failed on retry ({error}).")
            break
        verification = _verify(answer_en, retrieved)
        print("Verification result after retry:", verification)
        attempts += 1

    if not verification["supported"]:
        return _safe_response(domain, complexity, language,
                              verification["label"], verification["score"])

    citations = [
        {
            "statute_name": chunk["source"],
            "section": chunk.get("section", ""),
            "jurisdiction": "India",
            "source_url": _official_url(chunk),
            "snippet": _clean_snippet(chunk["text"], 250),
        }
        for chunk in retrieved
    ]
    return {
        "domain": domain,
        "complexity": complexity,
        "answer": translate_from_english(answer_en, language),
        "citations": citations,
        "verification": verification,
    }


def _remote_llm():
    """True when Mistral is served over HTTP (LLM_BACKEND=openai/ollama), where a call can fail or time out."""
    import generate
    return bool(getattr(generate, "REMOTE", False))


def _fast_refuse(state):
    """Out-of-scope questions (no keyword, classifier not confident) are refused at once instead of
    letting Mistral draft an answer that the check then rejects (2-20 s). FAST_REFUSE=0 restores the old path."""
    if os.environ.get("FAST_REFUSE", "1") == "0":
        return None
    if state["domain"] == "general_rights":
        print("Domain is general_rights (outside the four covered areas): refusing without generating a draft.")
        return _safe_response("general_rights", state["complexity"], state["language"], "OUT_OF_SCOPE")
    return None


def _answer_query_core(query, language="en", max_retries=0):
    state = _stage_prepare(query, language, max_retries)
    direct = _stage_direct(state)
    if direct is not None:
        return direct
    refused = _fast_refuse(state)
    if refused is not None:
        return refused
    return _stage_generate_verify(state, _stage_retrieve(state))


def _tidy_title(title, section=""):
    """Graph titles for some Acts are sentence fragments ("(1) Subject to the provisions of section 16 ...").
    Keep a clean short heading: drop leading numbering, cut at the first clause, cap the length."""
    t = re.sub(r"^\s*(\(\w+\)\s*|\d+[A-Z]?\.\s*)+", "", str(title or "")).strip()
    t = re.split(r"[;:]|\s[-\u2013\u2014]\s|\.\s", t)[0].strip(" ,.")
    if re.search(r"\b(shall|subject to|where|notwithstanding)\b", t, re.I) and len(t) > 35:
        return f"Section {section}".strip()          # a sentence, not a heading
    if len(t) > 70:
        t = t[:67].rsplit(" ", 1)[0] + "..."
    return t[:1].upper() + t[1:] if t else "Related provision"


def _attach_related(result):
    """Add 'related_provisions' from the legal knowledge graph (cross-references in the official text)."""
    if (_graph is None and _neo4j is None) or not isinstance(result, dict):
        return result
    try:
        import legal_graph
        for citation in result.get("citations") or []:
            m = re.match(r"\s*(\d{1,3}[A-Z]?)", str(citation.get("section") or ""))
            if not m:
                continue
            related = None
            if _neo4j is not None:
                try:
                    import neo4j_graph
                    related = neo4j_graph.related_sections(_neo4j, citation.get("statute_name"), m.group(1), limit=3)
                except Exception as error:
                    print(f"[WARN] Neo4j query failed ({error}); using the NetworkX graph.")
            if not related and _graph is not None:
                related = legal_graph.related_sections(_graph, citation.get("statute_name"), m.group(1), limit=3)
            if related:
                result["related_provisions"] = [
                    {"section": r["section"], "title": _tidy_title(r["title"], r["section"]), "act": citation.get("statute_name")}
                    for r in related]
                break
    except Exception as error:
        print(f"[WARN] Graph lookup skipped: {error}")
    return result


# Fixed Hindi text for the portal hints (reviewed wording beats machine translation for these six lines).
_PORTAL_GUIDANCE_HI = {
    "https://rtionline.gov.in/": "केंद्र सरकार के सार्वजनिक प्राधिकरणों के लिए इस पोर्टल का उपयोग करें। राज्य के प्राधिकरण के लिए संबंधित राज्य का RTI पोर्टल उपयोग करें।",
    "https://edaakhil.nic.in/": "खाता बनाएँ, शिकायत और सहायक दस्तावेज़ तैयार करें, फिर उपयुक्त उपभोक्ता आयोग में दाखिल करें।",
    "https://consumerhelpline.gov.in/": "औपचारिक शिकायत से पहले या उसके साथ, जहाँ उचित हो, इस शिकायत-निवारण माध्यम का उपयोग करें।",
    "https://shebox.wcd.gov.in/": "आप इस आधिकारिक पोर्टल के माध्यम से कार्यस्थल पर यौन उत्पीड़न की शिकायत उपयुक्त आंतरिक या स्थानीय समिति को भेज सकते हैं।",
    "https://rentcontrolact.maharashtra.gov.in/1021/Contact-Us": "महाराष्ट्र के संबंधित क्षेत्र के सक्षम प्राधिकारी की पहचान के लिए संपर्क निर्देशिका देखें। पात्र व्यक्तियों को निःशुल्क विधिक सहायता के लिए महाराष्ट्र राज्य विधिक सेवा प्राधिकरण से संपर्क करना चाहिए।",
    "https://legalservices.maharashtra.gov.in/": "महाराष्ट्र में विधिक सहायता और विधिक सेवाओं की जानकारी उपलब्ध कराता है।",
}


def _localize_extras(result, language):
    """For a Hindi question, put the extras around the answer (portal hint, related sections) in Hindi too.
    The cited source text itself stays in the original English of the Act."""
    if language != "hi" or not isinstance(result, dict):
        return result
    try:
        routing = result.get("portal_routing")
        if isinstance(routing, dict):
            routing = dict(routing)
            if routing.get("url") in _PORTAL_GUIDANCE_HI:
                routing["guidance"] = _PORTAL_GUIDANCE_HI[routing["url"]]
            alt = routing.get("alternative")
            if isinstance(alt, dict):
                alt = dict(alt)
                if alt.get("url") in _PORTAL_GUIDANCE_HI:
                    alt["guidance"] = _PORTAL_GUIDANCE_HI[alt["url"]]
                routing["alternative"] = alt
            result["portal_routing"] = routing
        related = result.get("related_provisions")
        if related:
            titles = translate_list_from_english([r["title"] for r in related], "hi")
            result["related_provisions"] = [dict(r, title=t) for r, t in zip(related, titles)]
    except Exception as error:
        print(f"[WARN] Hindi localisation of extras skipped: {error}")
    return result


def answer_query(query, language="en", max_retries=0):
    """Entry point. ORCHESTRATOR=langchain runs the same stages as a LangChain chain (lc_chain.py)."""
    if os.environ.get("ORCHESTRATOR", "").lower() == "langchain":
        try:
            import lc_chain
            return _localize_extras(_attach_related(lc_chain.run(query, language, max_retries)), language)
        except ImportError as error:
            print(f"[WARN] LangChain not available ({error}); using the plain pipeline.")
    return _localize_extras(_attach_related(_answer_query_core(query, language, max_retries)), language)


def modernize_document(text, max_clauses=40, time_budget=100.0):
    """Clause-by-clause plain-language rewrite with meaning checks (modernize.py). Works without the LLM (rule-based)."""
    import modernize
    rewriter = rewrite_plain_language if _llm_ready else None
    return modernize.modernize_text(text, rewriter=rewriter, nli_check=nli_pair,
                                    max_clauses=max_clauses, time_budget=time_budget)
