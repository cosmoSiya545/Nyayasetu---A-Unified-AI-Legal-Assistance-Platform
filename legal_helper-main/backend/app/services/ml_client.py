"""
Bridge from the website backend to the NyayaSetu model service.

The model service (final_build/src, started with uvicorn on port 8001) is a
SEPARATE process with its own virtual environment. The website backend calls
it over HTTP instead of importing torch/transformers, so:
  * the two virtual environments never need to be merged,
  * the GPU models are loaded once, by one process,
  * if the model service is not running, build_answer() falls back to the
    website's existing curated engine instead of failing.

Uses only the Python standard library. Put this file at:
    backend/app/services/ml_client.py

Settings (environment variables, all optional):
    ML_SERVICE_URL      default http://127.0.0.1:8001
    ML_SERVICE_TIMEOUT  seconds, default 180 (the slow, generated-answer path can take a while)
    ML_SERVICE_ENABLED  default true; set to false to force the old curated engine
"""
import json
import logging
import os
import re
import urllib.error
import urllib.request
from typing import Dict, List, Optional

logger = logging.getLogger("legal-platform")

DISCLAIMER = (
    "This is general information, not legal advice. For your specific situation, "
    "please consult a qualified legal professional."
)

# Fixed wording for the parts of an answer that are not the legal text itself, per answer language.
_TEXT = {
    "en": {
        "next": "Where to take this next:",
        "also": "Also useful:",
        "related": "Related provisions in the same Act:",
        "section": "Section",
        "extractive": "_This answer summarises the cited provision of the official text. "
                      "Please read the source below for the exact wording._",
        "checked": "_This answer passed an automated consistency check against the cited "
                   "sources. Please confirm it against the source text._",
        "disclaimer": DISCLAIMER,
    },
    "hi": {
        "next": "आगे कहाँ जाएँ:",
        "also": "यह भी उपयोगी:",
        "related": "इसी अधिनियम के संबंधित प्रावधान:",
        "section": "धारा",
        "extractive": "_यह उत्तर आधिकारिक पाठ के उद्धृत प्रावधान का सार है। "
                      "सटीक शब्दों के लिए कृपया नीचे दिया गया स्रोत पढ़ें (स्रोत मूल अंग्रेज़ी में है)।_",
        "checked": "_यह उत्तर उद्धृत स्रोतों के विरुद्ध स्वचालित संगति-जाँच से गुज़रा है। "
                   "कृपया इसे स्रोत पाठ से मिलाकर देख लें।_",
        "disclaimer": "यह सामान्य जानकारी है, कानूनी सलाह नहीं। अपनी विशिष्ट स्थिति के लिए कृपया "
                      "किसी योग्य कानूनी पेशेवर से परामर्श करें।",
    },
}

# The website only knows these four domains plus "general".
WEBSITE_DOMAINS = {"tenant", "consumer", "harassment", "rti"}
# The website's ComplexityBadge only styles Low / Medium / High.
COMPLEXITY_MAP = {"simple": "Low", "low": "Low", "medium": "Medium",
                  "complex": "High", "high": "High"}

# Column limits from backend/app/models/chat.py (PostgreSQL enforces them).
_MAX_STATUTE, _MAX_SECTION, _MAX_JURISDICTION, _MAX_URL = 255, 120, 120, 500


def _settings():
    return (
        os.getenv("ML_SERVICE_URL", "http://127.0.0.1:8001").rstrip("/"),
        float(os.getenv("ML_SERVICE_TIMEOUT", "180")),
        os.getenv("ML_SERVICE_ENABLED", "true").strip().lower() not in ("0", "false", "no", "off"),
    )


def _clip(value, limit):
    value = re.sub(r"\s+", " ", str(value or "")).strip()
    return value if len(value) <= limit else value[: limit - 1].rstrip() + "…"


def _short_section(section):
    """'7. Disposal of request.—(1) Subject to ...' -> '7. Disposal of request.'"""
    return _clip(re.split(r"\s*—", str(section or ""), maxsplit=1)[0], _MAX_SECTION)


def _shape_citations(raw) -> List[Dict]:
    citations = []
    for item in raw or []:
        if not isinstance(item, dict):
            continue
        name = _clip(item.get("statute_name"), _MAX_STATUTE)
        if not name:
            continue
        url = str(item.get("source_url") or "").strip()
        # Exactly the five columns of the Citation model; extra keys would crash Citation(**c).
        citations.append({
            "statute_name": name,
            "section": _short_section(item.get("section")) or None,
            "jurisdiction": _clip(item.get("jurisdiction") or "India", _MAX_JURISDICTION),
            "source_url": url[:_MAX_URL] if url.lower().startswith(("http://", "https://")) else None,
            "snippet": str(item.get("snippet") or "").strip() or None,
        })
    return citations


def _portal_markdown(routing, t=None) -> Optional[str]:
    t = t or _TEXT["en"]
    if not isinstance(routing, dict):
        return None
    url = str(routing.get("url") or "")
    if not url.lower().startswith(("http://", "https://")):
        return None
    line = f"**{t['next']}** [{routing.get('title') or url}]({url})"
    if routing.get("guidance"):
        line += f" — {routing['guidance']}"
    alt = routing.get("alternative")
    if isinstance(alt, dict) and str(alt.get("url") or "").lower().startswith(("http://", "https://")):
        line += f"\n\n{t['also']} [{alt.get('title') or alt['url']}]({alt['url']})"
        if alt.get("guidance"):
            line += f" — {alt['guidance']}"
    return line


def _compose(result: Dict, language: str = "en") -> Optional[Dict]:
    t = _TEXT.get(language, _TEXT["en"])
    answer = result.get("answer")
    if not isinstance(answer, str) or not answer.strip():
        return None

    domain = str(result.get("domain") or "").lower()
    domain = domain if domain in WEBSITE_DOMAINS else "general"
    complexity = COMPLEXITY_MAP.get(str(result.get("complexity") or "").lower(), "Medium")

    verification = result.get("verification") if isinstance(result.get("verification"), dict) else {}
    parts = [answer.strip()]
    portal = _portal_markdown(result.get("portal_routing"), t)
    if portal:
        parts.append(portal)
    related = result.get("related_provisions")
    if isinstance(related, list) and related:
        items = [f"{t['section']} {r['section']} ({r['title']})" for r in related
                 if isinstance(r, dict) and r.get("section") and r.get("title")]
        if items:
            parts.append(f"**{t['related']}** " + "; ".join(items[:3]) + ".")
    if verification.get("label") == "EXTRACTIVE_PRIMARY_SOURCE":
        parts.append(t["extractive"])
    elif verification.get("supported"):
        parts.append(t["checked"])
    parts.append(f"> {t['disclaimer']}")

    return {
        "domain": domain,
        "complexity": complexity,
        "answer": "\n\n".join(parts),
        "citations": _shape_citations(result.get("citations")),
    }


def _detect_language(text: str) -> str:
    """'hi' when the question is mostly Devanagari (Hindi), otherwise 'en'."""
    letters = [c for c in str(text) if c.isalpha()]
    if not letters:
        return "en"
    devanagari = sum(1 for c in letters if "\u0900" <= c <= "\u097f")
    return "hi" if devanagari / len(letters) > 0.4 else "en"


def ask_model_service(query: str) -> Optional[Dict]:
    """
    Return a dict shaped exactly like legal_engine.build_answer():
        {domain, complexity, answer, citations}
    or None when the model service is disabled/unreachable/returns something unusable,
    in which case the caller should use the existing curated engine.
    """
    base_url, timeout, enabled = _settings()
    if not enabled:
        return None
    language = _detect_language(query)
    request = urllib.request.Request(
        base_url + "/query",
        data=json.dumps({"question": query, "language": language}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
        logger.warning("Model service unavailable (%s); using the curated engine.", error)
        return None
    if not isinstance(result, dict):
        return None
    return _compose(result, language)


# --------------------------------------------------------------------------
# Document modernizer (model service: POST /modernize and /modernize/text)
# --------------------------------------------------------------------------
def _modernize_timeout():
    # Each section is rewritten by Mistral (a failed check means a second try),
    # so this is much longer than the question timeout.
    return float(os.getenv("ML_MODERNIZE_TIMEOUT", "900"))


def _post_modernize(request):
    """Return (result_dict, None) or (None, user_message_or_None).
    A user_message means the model service understood but refused (e.g. too long);
    None means the service is simply unavailable."""
    try:
        with urllib.request.urlopen(request, timeout=_modernize_timeout()) as response:
            result = json.loads(response.read().decode("utf-8"))
        return (result, None) if isinstance(result, dict) and "paragraphs" in result else (None, None)
    except urllib.error.HTTPError as error:
        try:
            detail = json.loads(error.read().decode("utf-8")).get("detail")
        except Exception:
            detail = None
        if error.code in (413, 422) and isinstance(detail, str):
            return None, detail
        logger.warning("Modernizer returned HTTP %s: %s", error.code, detail)
        return None, None
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
        logger.warning("Modernizer unavailable (%s).", error)
        return None, None


def ask_modernize_text(text: str, max_paragraphs: int = 15):
    base_url, _, enabled = _settings()
    if not enabled:
        return None, None
    request = urllib.request.Request(
        base_url + "/modernize/text",
        data=json.dumps({"text": text, "max_paragraphs": max_paragraphs}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    return _post_modernize(request)


def ask_modernize_file(data: bytes, filename: str, max_paragraphs: int = 15):
    """Send the original file (needed for scans and images, which the model
    service reads with OCR). Needs python-multipart in the model service."""
    base_url, _, enabled = _settings()
    if not enabled:
        return None, None
    boundary = "----nyayasetu" + os.urandom(8).hex()
    safe_name = re.sub(r'[^A-Za-z0-9._-]', "_", filename or "document")
    body = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
        f"filename=\"{safe_name}\"\r\nContent-Type: application/octet-stream\r\n\r\n"
    ).encode("utf-8") + data + f"\r\n--{boundary}--\r\n".encode("utf-8")
    request = urllib.request.Request(
        base_url + f"/modernize?max_paragraphs={int(max_paragraphs)}",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    return _post_modernize(request)


def format_modernized(result: Dict) -> str:
    """Turn the model service's section-by-section result into plain text for the
    existing two-pane page (no database change needed)."""
    summary = result.get("summary", {})
    lines = [
        "Plain-language version (AI rewrite, checked section by section)",
        f"{summary.get('sections_processed', 0)} section(s): "
        f"{summary.get('checks_passed', 0)} passed the checks, "
        f"{summary.get('needs_review', 0)} need a closer look, "
        f"{summary.get('kept_original', 0)} kept in the original wording, "
        f"{summary.get('skipped_noisy', 0)} skipped as scan noise, "
        f"{summary.get('already_plain', 0)} already plain English (kept as written).",
        "",
    ]
    footnotes = ""
    for section in result.get("paragraphs", []):
        if section.get("status") == "footnotes":
            footnotes = section.get("simplified", "").strip()
            continue
        lines.append(section.get("simplified", "").strip())
        status = section.get("status")
        if status == "needs_review":
            lines.append("  ⚠ Please check against the original: " + "; ".join(section.get("notes", [])))
        elif status == "skipped_noisy":
            lines.append("  ⚠ Not rewritten: this looks like scan noise.")
        elif status == "kept_original":
            lines.append("  ⚠ The original wording is shown here because the rewrite "
                         "did not pass the safety checks.")
        lines.append("")
    if footnotes:
        lines += ["Footnotes and references (original wording, not rewritten):", footnotes, ""]
    terms = {}
    for section in result.get("paragraphs", []):
        for item in section.get("glossary", []):
            terms[item["term"]] = item["meaning"]
    if terms:
        lines.append("Old legal words in this document:")
        lines += [f"  • {t}: {m}" for t, m in terms.items()]
        lines.append("")
    for warning in result.get("warnings", []):
        lines.append("Note: " + warning)
    lines.append(result.get("disclaimer", ""))
    return "\n".join(lines).strip()


# --------------------------------------------------------------------------
# Background modernizer jobs (long documents)
# --------------------------------------------------------------------------
def _get_json(path, timeout=15):
    base_url, _, _ = _settings()
    try:
        with urllib.request.urlopen(base_url + path, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as error:
        logger.warning("Modernizer job poll failed (%s).", error)
        return None


def start_modernize_job_text(text: str):
    """Return (job_id, None) | (None, user_message) | (None, None) when unavailable."""
    base_url, _, enabled = _settings()
    if not enabled:
        return None, None
    request = urllib.request.Request(
        base_url + "/modernize/jobs/text",
        data=json.dumps({"text": text}).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    return _post_job(request)


def start_modernize_job_file(data: bytes, filename: str):
    base_url, _, enabled = _settings()
    if not enabled:
        return None, None
    boundary = "----nyayasetu" + os.urandom(8).hex()
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", filename or "document")
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
            f"filename=\"{safe_name}\"\r\nContent-Type: application/octet-stream\r\n\r\n"
            ).encode("utf-8") + data + f"\r\n--{boundary}--\r\n".encode("utf-8")
    request = urllib.request.Request(
        base_url + "/modernize/jobs", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}, method="POST")
    return _post_job(request)


def _post_job(request):
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.loads(response.read().decode("utf-8")).get("job_id"), None
    except urllib.error.HTTPError as error:
        try:
            detail = json.loads(error.read().decode("utf-8")).get("detail")
        except Exception:
            detail = None
        return (None, detail) if error.code in (413, 422) and isinstance(detail, str) else (None, None)
    except Exception as error:
        logger.warning("Could not start modernizer job (%s).", error)
        return None, None


def get_modernize_job(job_id: str):
    return _get_json(f"/modernize/jobs/{job_id}")


def format_job(job: Dict) -> str:
    """Text for the existing two-pane page: progress line + every section done so far."""
    state, done, total = job.get("state"), job.get("done", 0), job.get("total", 0)
    if state in ("queued", "running"):
        eta = job.get("eta_seconds")
        head = f"Working: {done} of {total} sections done" + (
            f" (about {max(1, round(eta / 60))} min left)" if eta else "") + ". Sections appear below as they finish."
    elif state == "cancelled":
        head = f"Stopped after {done} of {total} sections."
    elif state == "failed":
        head = f"Stopped by an error after {done} of {total} sections. Please click Simplify again."
    else:
        head = "Finished."
    return head + "\n\n" + format_modernized(job)
