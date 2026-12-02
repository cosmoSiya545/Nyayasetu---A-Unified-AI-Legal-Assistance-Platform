"""
Step 7 — NLI-based consistency check between a generated claim and
its retrieved source text.
"""
from transformers import pipeline
from config import NLI_MODEL

_nli = None


def load_nli():
    global _nli
    print(f"Loading verification model: {NLI_MODEL}...")
    import torch
    device = 0 if torch.cuda.is_available() else -1
    _nli = pipeline("text-classification", model=NLI_MODEL, device=device)
    print("Verification model ready.")


def check_consistency(claim, source_text, entail_threshold=0.5):
    if _nli is None:
        raise RuntimeError("Call load_nli() before check_consistency()")

    # Pass a real premise/hypothesis pair to the NLI tokenizer. Manually
    # inserting separator tokens produced unstable neutral labels, especially
    # when the legal source was long.
    try:
        result = _nli(
            {"text": source_text, "text_pair": claim},
            truncation="only_first",
            max_length=512,
        )[0]
    except Exception:
        # Compatibility fallback for older Transformers pipeline versions.
        result = _nli(f"{source_text} </s></s> {claim}", truncation=True)[0]
    label = result["label"]
    score = result["score"]
    supported = (label.upper() in ("ENTAILMENT", "LABEL_2")) and score >= entail_threshold
    return {"label": label, "score": float(score), "supported": supported}


# ---------------------------------------------------------------------------------------------
# Windowed, claim-by-claim verification.
# The original check above feeds ALL retrieved text to the NLI model as one premise, but the model reads only
# about 512 tokens, so a long section is cut off and a correct answer whose supporting sentence sits later in
# the text is scored "neutral" and refused. Here each claim sentence of the answer is compared with every
# window (about 1200 characters) of every retrieved passage, and a claim counts as supported when ANY window
# entails it. The answer is supported only when EVERY substantive claim is supported.
# ---------------------------------------------------------------------------------------------
import re as _re

_BOILERPLATE = _re.compile(r"\b(consult|not legal advice|legal professional|seek legal|qualified lawyer|advocate)\b", _re.I)


def _claims(answer):
    sentences = [s.strip() for s in _re.split(r"(?<=[.!?])\s+|\n+", str(answer)) if s and s.strip()]
    claims = [s for s in sentences if len(s) >= 20 and not _BOILERPLATE.search(s)]
    return claims[:6] or [str(answer).strip()]


def _windows(passage, limit=1200):
    text = _re.sub(r"\s+", " ", str(passage)).strip()
    if len(text) <= limit:
        return [text] if text else []
    sentences = _re.split(r"(?<=[.;:])\s+", text)
    windows, current = [], []
    for sentence in sentences:
        if current and sum(len(s) + 1 for s in current) + len(sentence) > limit:
            windows.append(" ".join(current))
            current = current[-1:]          # one sentence of overlap
        current.append(sentence)
    if current:
        windows.append(" ".join(current))
    return windows


def _entail_prob(scores):
    by_label = {str(s["label"]).upper(): float(s["score"]) for s in scores}
    return by_label.get("ENTAILMENT", by_label.get("LABEL_2", 0.0)), by_label.get("CONTRADICTION", by_label.get("LABEL_0", 0.0))


def check_consistency_windowed(answer, passages, entail_threshold=0.5):
    if _nli is None:
        raise RuntimeError("Call load_nli() before check_consistency_windowed()")
    claims = _claims(answer)
    windows = [w for p in passages for w in _windows(p)][:24]
    if not windows:
        return {"label": "NEUTRAL", "score": 0.0, "supported": False, "claims": []}
    pairs = [{"text": w, "text_pair": c} for c in claims for w in windows]
    raw = _nli(pairs, top_k=None, truncation="only_first", max_length=512, batch_size=16)
    if raw and isinstance(raw[0], dict):
        raw = [raw]
    probs = [_entail_prob(r) for r in raw]
    detail, worst, contradicted = [], 1.0, False
    for i, claim in enumerate(claims):
        chunk = probs[i * len(windows):(i + 1) * len(windows)]
        best = max(p[0] for p in chunk)
        contra = max(p[1] for p in chunk)
        detail.append({"claim": claim[:120], "entailment": round(best, 3)})
        worst = min(worst, best)
        contradicted |= best < entail_threshold and contra >= 0.8
    supported = worst >= entail_threshold
    label = "ENTAILMENT" if supported else ("CONTRADICTION" if contradicted else "NEUTRAL")
    return {"label": label, "score": float(worst), "supported": supported, "claims": detail}


def nli_pair(premise, hypothesis):
    """(entailment, contradiction) probability of hypothesis given premise (used by the document modernizer)."""
    if _nli is None:
        raise RuntimeError("Call load_nli() before nli_pair()")
    raw = _nli([{"text": premise, "text_pair": hypothesis}], top_k=None, truncation="only_first", max_length=512)
    if raw and isinstance(raw[0], dict):
        raw = [raw]
    return _entail_prob(raw[0])
