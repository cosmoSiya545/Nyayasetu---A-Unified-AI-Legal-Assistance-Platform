"""
Document modernization (Review 1, objective 4 / methodology step 7).

Takes an old or archaic legal document (PDF / DOCX / TXT / scanned image),
extracts its text (OCR fallback for scans), rewrites it paragraph by
paragraph in plain contemporary English, and CHECKS that the rewrite kept the
legally critical details. A paragraph whose rewrite fails the checks is
returned UNCHANGED and flagged, never silently altered.

What the checks do (deterministic, no extra model):
  HARD (failure -> original paragraph is kept, status "kept_original"):
    * every number / amount / date in the original appears in the rewrite
    * a negation ("not", "no", "never", "without" ...) is not lost altogether
    * qualifiers such as "without interest", "except ...", "unless ..." survive
  SOFT (rewrite kept, but flagged "needs_review"):
    * a number written in words changed (e.g. "twelve months" -> "one year")
    * a legal term with its own meaning is swapped (e.g. "licence fee" -> "rent")
    * wording after "no"/"not"/"never" changed, or the length changed a lot
  A paragraph with no flags is "checks_passed". That means it passed these
  mechanical checks only; it does NOT mean the meaning is guaranteed identical.

This is a reading aid, not legal advice. The original document governs.
"""
import io
import os
import re
import shutil

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_CHARS = 30000
DEFAULT_MAX_PARAGRAPHS = 12
# Background jobs (long documents) use these instead of the small synchronous limits.
JOB_MAX_CHARS = int(os.getenv("MODERNIZE_JOB_MAX_CHARS", "400000"))
JOB_MAX_SECTIONS = int(os.getenv("MODERNIZE_JOB_MAX_SECTIONS", "400"))
PARAGRAPH_TARGET_CHARS = 1200
# "fast" (default): sections that are already plain English are kept, not sent to Mistral.
# "full": rewrite every section.  Batch: how many sections Mistral rewrites per call (1 = off).
MODE = os.getenv("MODERNIZE_MODE", "fast").strip().lower()
BATCH_SIZE = max(1, int(os.getenv("MODERNIZE_BATCH", "4")))

DISCLAIMER = (
    "This is an automatically generated plain-language explanation to help you "
    "read the document. It is not legal advice and may contain errors. The "
    "original document is the legally binding text."
)

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".png", ".jpg", ".jpeg"}


class ModernizeError(Exception):
    """Raised for user-facing problems. `status` is the suggested HTTP code."""

    def __init__(self, message, status=422):
        super().__init__(message)
        self.status = status


# --------------------------------------------------------------------------
# Text extraction
# --------------------------------------------------------------------------
def _tesseract_available():
    try:
        import pytesseract  # noqa: F401
    except ImportError:
        return False
    if shutil.which("tesseract"):
        return True
    for path in (r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                 r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"):
        if os.path.exists(path):
            import pytesseract
            pytesseract.pytesseract.tesseract_cmd = path
            return True
    return False


def _ocr_image(image):
    import pytesseract
    return pytesseract.image_to_string(image)


def _extract_pdf_pages(data):
    try:
        import fitz  # PyMuPDF; may be blocked by Windows application control
    except Exception:
        fitz = None
    if fitz is not None:
        doc = fitz.open(stream=data, filetype="pdf")
        try:
            return [page.get_text() for page in doc]
        finally:
            doc.close()
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    return [(page.extract_text() or "") for page in reader.pages]


def _ocr_pdf(data):
    if not _tesseract_available():
        raise ModernizeError(
            "This PDF looks scanned (no selectable text) and OCR is not available on "
            "this machine. Install Tesseract OCR, or upload a text-based PDF, DOCX or TXT."
        )
    try:
        from pdf2image import convert_from_bytes
    except ImportError:
        raise ModernizeError("Scanned PDF support needs the 'pdf2image' package (and Poppler).")
    try:
        images = convert_from_bytes(data, dpi=200)
    except Exception as error:
        raise ModernizeError(
            "Could not render the scanned PDF for OCR (Poppler is probably not installed): "
            f"{str(error)[:120]}"
        )
    return [_ocr_image(image) for image in images]


def extract_text(data, filename):
    """Return (text, method). Raises ModernizeError for unsupported/unreadable input."""
    text, method, _ = extract_text_ex(data, filename)
    return text, method


def extract_text_ex(data, filename):
    """Return (text, method, cleaning_report). Scan-like sources (PDF, OCR) are cleaned page by page."""
    if len(data) > MAX_FILE_BYTES:
        raise ModernizeError("File is larger than 10 MB.", status=413)
    ext = os.path.splitext(filename or "")[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ModernizeError(
            f"Unsupported file type '{ext or 'unknown'}'. Use PDF, DOCX, TXT, PNG or JPG."
        )

    if ext == ".txt":
        for encoding in ("utf-8-sig", "utf-16", "cp1252"):
            try:
                return data.decode(encoding), "text", []
            except (UnicodeDecodeError, UnicodeError):
                continue
        raise ModernizeError("Could not decode the text file.")

    if ext == ".docx":
        from docx import Document
        try:
            document = Document(io.BytesIO(data))
        except Exception:
            raise ModernizeError("Could not read this DOCX file.")
        parts = [p.text for p in document.paragraphs]
        for table in document.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text.strip() for cell in row.cells))
        return "\n\n".join(parts), "docx", []

    if ext == ".pdf":
        try:
            pages = _extract_pdf_pages(data)
        except Exception:
            raise ModernizeError("Could not read this PDF file (it may be corrupted or encrypted).")
        # Fewer than ~40 characters per page means a scan, not a text PDF.
        if len("".join(pages).strip()) < 40 * max(len(pages), 1):
            text, report = clean_pages(_ocr_pdf(data))
            return text, "ocr_pdf", report
        text, report = clean_pages(pages)
        return text, "pdf_text", report

    # images
    if not _tesseract_available():
        raise ModernizeError(
            "OCR is not available on this machine, so image files cannot be read. "
            "Install Tesseract OCR or upload a PDF, DOCX or TXT."
        )
    from PIL import Image
    try:
        text, report = clean_pages([_ocr_image(Image.open(io.BytesIO(data)))])
        return text, "ocr_image", report
    except Exception:
        raise ModernizeError("Could not read this image.")


# --------------------------------------------------------------------------
# Cleaning of extracted page text (scan noise, running headers, footnotes)
# --------------------------------------------------------------------------
FOOTNOTE_MARK = "\n\n<<<NYAYASETU_FOOTNOTES>>>\n\n"
_JUNK_CHARS = re.compile(r"[\^■«»•¦~*]+")
_PAGE_NUMBER = re.compile(r"^\W*(?:\d{1,4}|[ivxlcdm]{1,7})\W*$", re.IGNORECASE)
_SIGNATURE = re.compile(r"^\s*[IVX\d]{1,3}\s*[—–-]\s*[A-Z]\s*$")
_FOOTNOTE_START = re.compile(r"^\s*(?:\d{1,3}|[Xx*†‡])[\s.]+\S")
_FOOTNOTE_CUE = re.compile(
    r"\b(?:Subs|Ins|Omitted|Rep|Vol|pp?\.|Ibid|ibid|See|see also|op\. ?cit|Cf|Chapter|Document|"
    r"Reg|Act of|Sec\.|Section|w\.e\.f|Gazette|History|Government of|Charter)\b")


def _is_running_header(line):
    s = line.strip()
    if not s or len(s) > 75:
        return False
    if _PAGE_NUMBER.match(s) or _SIGNATURE.match(s):
        return True
    words = re.findall(r"[A-Za-z0-9]+", s)
    if len(words) > 7 or not words:
        return False
    def _caps_like(w):      # OCR often turns letters into digits/symbols: C0N8TI, D00DMENT8
        letters = [c for c in w if c.isalpha()]
        return bool(letters) and all(c.isupper() for c in letters)
    has_caps_word = any(_caps_like(w) and len(w) >= 6 for w in words)
    roman = lambda w: bool(re.fullmatch(r"[ivxlcdmIVXLCDM]{1,7}", w))
    others_ok = all(_caps_like(w) or w.isdigit() or roman(w) or (w.islower() and len(w) <= 6)
                    for w in words)
    return has_caps_word and others_ok


def clean_page(page_text):
    """Clean ONE page: returns (body_text, footnote_text, notes). Works on scan-like text; the
    rules are conservative (only the first/last lines of a page are treated as headers)."""
    notes = {"junk_symbols": 0, "headers": 0, "footnote_lines": 0}
    text = (page_text or "").replace("\r\n", "\n")
    # Words split across lines: "fort¬\nress" / "unneces-\nsary".
    text = re.sub(r"¬\s*\n\s*", "", text)
    text = re.sub(r"(?<=[a-z])-\n\s*(?=[a-z])", "", text)
    lines = [l.rstrip() for l in text.split("\n")]
    nonempty = [i for i, l in enumerate(lines) if l.strip()]
    # Running header / page number / signature at the top or bottom of the page.
    for i in nonempty[:2] + nonempty[-2:]:
        if _is_running_header(lines[i]):
            lines[i] = ""
            notes["headers"] += 1
    # Footnote block: from the first numbered, citation-like line in the last 10 lines to the end.
    nonempty = [i for i, l in enumerate(lines) if l.strip()]
    tail = nonempty[-10:]
    start = next((i for i in tail if _FOOTNOTE_START.match(lines[i]) and _FOOTNOTE_CUE.search(lines[i])
                  and i != nonempty[0]), None)
    footnotes = []
    if start is not None:
        footnotes = [l.strip() for l in lines[start:] if l.strip()]
        lines = lines[:start]
        notes["footnote_lines"] += len(footnotes)
    body = "\n".join(lines)
    before = len(body)
    body = _JUNK_CHARS.sub("", body)
    body = body.replace("‘‘", "“").replace("’’", "”").replace("''", "”")
    notes["junk_symbols"] += before - len(body)
    # Drop lines that are mostly symbols (stamps, rules, ornaments).
    kept = []
    for l in body.split("\n"):
        t = l.strip()
        if t and sum(c.isalnum() for c in t) / len(t) < 0.5:
            continue
        kept.append(l)
    return "\n".join(kept).strip(), "\n".join(footnotes), notes


def clean_pages(pages):
    """pages: list of page strings -> (text_with_footnote_block, report_lines)."""
    bodies, foots = [], []
    total = {"junk_symbols": 0, "headers": 0, "footnote_lines": 0}
    dropped_pages = 0
    for page in pages:
        body, foot, n = clean_page(page)
        for k in total:
            total[k] += n[k]
        if not body or is_noisy(body):
            dropped_pages += 1
            body = ""
        if body:
            bodies.append(body)
        if foot and body:
            foots.append(foot)
    text = "\n\n".join(bodies)
    if foots:
        text += FOOTNOTE_MARK + "\n".join(foots)
    report = []
    if dropped_pages:
        report.append(f"{dropped_pages} page(s) that were blank or scan noise (stamps, library marks) were left out.")
    if total["headers"]:
        report.append(f"{total['headers']} page header/page-number line(s) were removed.")
    if total["footnote_lines"]:
        report.append(f"{total['footnote_lines']} footnote line(s) were moved to the end and are shown unchanged.")
    if total["junk_symbols"] > 20:
        report.append(f"{total['junk_symbols']} stray scan symbols were removed.")
    return text, report


def split_footnotes(text):
    if FOOTNOTE_MARK.strip() in (text or ""):
        body, _, notes = text.partition(FOOTNOTE_MARK.strip())
        return body.strip(), notes.strip()
    return text, ""


def footnote_section(index, notes):
    return {"index": index, "original": notes, "simplified": notes, "status": "footnotes",
            "notes": [], "glossary": []}


# --------------------------------------------------------------------------
# Splitting
# --------------------------------------------------------------------------
def _clean(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x0c", "\n\n")
    text = re.sub(r"[ \t]+", " ", text)
    # Re-join lines broken mid-sentence by PDF layout, keep blank-line paragraph breaks.
    text = re.sub(r"(?<![\n.:;])\n(?!\n)", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_paragraphs(text, target=PARAGRAPH_TARGET_CHARS):
    paragraphs = [p.strip() for p in _clean(text).split("\n\n") if p.strip()]
    pieces = []
    for paragraph in paragraphs:
        if len(paragraph) <= target * 1.5:
            pieces.append(paragraph)
            continue
        sentences = re.split(r"(?<=[.;:])\s+(?=[A-Z0-9(])", paragraph)
        current = ""
        for sentence in sentences:
            if current and len(current) + len(sentence) > target:
                pieces.append(current.strip())
                current = ""
            current += sentence + " "
        if current.strip():
            pieces.append(current.strip())
    # Merge tiny fragments (headings, page numbers) into the next piece.
    merged = []
    carry = ""
    for piece in pieces:
        if len(piece) < 60 and not carry:
            carry = piece
            continue
        merged.append((carry + " " + piece).strip() if carry else piece)
        carry = ""
    if carry:
        merged.append(carry)
    return merged


# --------------------------------------------------------------------------
# Glossary (static, no model): archaic terms found in the original
# --------------------------------------------------------------------------
GLOSSARY = {
    "hereinafter": "from this point on in the document",
    "herein": "in this document",
    "hereby": "by this document",
    "hereto": "to this document",
    "thereof": "of that",
    "thereto": "to that",
    "therein": "in that",
    "aforesaid": "mentioned earlier",
    "aforementioned": "mentioned earlier",
    "whereas": "considering that (introduces background facts)",
    "witnesseth": "this document records that",
    "notwithstanding": "despite",
    "lessor": "the owner who gives the property on lease",
    "lessee": "the person who takes the property on lease",
    "licensor": "the owner who gives permission to use the property",
    "licensee": "the person given permission to use the property",
    "indemnify": "to compensate for loss or damage",
    "in lieu of": "instead of",
    "per annum": "per year",
    "per mensem": "per month",
    "inter alia": "among other things",
    "ipso facto": "by that fact alone",
    "viz.": "namely",
    "ejectment": "legal removal from the property",
    "demise": "lease (to give property on lease)",
    "covenant": "a formal promise in a contract",
    "forthwith": "immediately",
    "perpetuity": "forever",
    "executor": "person who carries out a will",
    "deponent": "person making a sworn statement",
}


def find_glossary_terms(text):
    lower = text.lower()
    found = []
    for term, meaning in GLOSSARY.items():
        pattern = r"(?<![a-z])" + re.escape(term) + r"(?![a-z])"
        if re.search(pattern, lower):
            found.append({"term": term, "meaning": meaning})
    return found


# --------------------------------------------------------------------------
# Meaning-preservation checks
# --------------------------------------------------------------------------
# These catch common, mechanical ways a rewrite can change a legal text. They
# CANNOT prove the meaning is preserved: a paragraph that passes is marked
# "checks_passed", not "correct". A person must still read it.
_NUMBER_RE = re.compile(r"(?<![A-Za-z\d])\d[\d,]*(?:\.\d+)?(?:(?=(?:st|nd|rd|th)\b)|(?![A-Za-z]))")
_NEGATIONS = ("not", "no", "never", "neither", "nor", "without", "cannot", "none")
_NUMBER_WORD_VALUES = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90, "hundred": 100, "thousand": 1000, "lakh": 100000,
    "crore": 10000000,
}
_VALUE_TO_WORD = {str(v): k for k, v in _NUMBER_WORD_VALUES.items()}
_OTHER_NUMBER_WORDS = ("half", "quarter")
# Cues whose following word is a legally significant qualifier ("without interest").
_HARD_QUALIFIER_CUES = ("without", "except", "unless", "excluding", "nor", "neither")
_SOFT_QUALIFIER_CUES = ("no", "not", "never")
_SKIP_WORDS = {"the", "a", "an", "any", "such", "of", "to", "in", "on", "by", "for", "his",
               "her", "their", "its", "said", "this", "that", "be", "been", "being", "is",
               "are", "was", "were", "shall", "will", "may", "must", "should", "have", "has"}
# Terms with distinct legal meanings that a rewrite must not swap.
_PROTECTED_TERMS = ("licence", "licensee", "licensor", "lessor", "lessee", "landlord", "tenant")
_INTRODUCED_TERMS = ("rent", "lease", "landlord", "tenant")


def _numbers(text):
    return {m.group(0).replace(",", "").rstrip(".") for m in _NUMBER_RE.finditer(text)}


def _words(text):
    return [w.replace("license", "licence") for w in re.findall(r"[a-z][a-z'-]*", text.lower())]


def _next_content_word(words, index):
    for word in words[index + 1:index + 4]:
        if word not in _SKIP_WORDS:
            return word
    return None


def _word_present(word, rewritten_words):
    stem = word[:5]
    return any(w == word or (len(stem) >= 5 and w.startswith(stem)) for w in rewritten_words)


def check_rewrite(original, rewritten):
    """Return (hard_failures, soft_warnings) as lists of strings."""
    hard, soft = [], []
    if not rewritten or not rewritten.strip():
        return ["empty rewrite"], soft

    original_words, rewritten_words = _words(original), _words(rewritten)
    rewritten_numbers = _numbers(rewritten)

    # Numbers / amounts / dates: a digit may be re-expressed as a word ("5" -> "five").
    missing = []
    for number in sorted(_numbers(original) - rewritten_numbers):
        word = _VALUE_TO_WORD.get(number)
        if not (word and word in rewritten_words):
            missing.append(number)
    if missing:
        hard.append("numbers/dates missing from rewrite: " + ", ".join(missing[:6]))

    # Negation must not vanish altogether.
    def has_negation(words):
        return any(w in _NEGATIONS or w.endswith("n't") for w in words)
    def negation_count(words):
        return sum(1 for w in words if w in _NEGATIONS or w.endswith("n't"))
    if has_negation(original_words) and not has_negation(rewritten_words):
        hard.append("a negation (not/no/never/without...) in the original was lost")
    elif negation_count(rewritten_words) < negation_count(original_words):
        # "shall not enter ... and shall not cut" -> "must not enter ... and must cut" kept one "not" and passed before
        hard.append("fewer negations (not/no/never/without...) than in the original")

    # Qualifiers such as "without interest" / "except ..." / "unless ...".
    for index, word in enumerate(original_words):
        if word in _HARD_QUALIFIER_CUES:
            target = _next_content_word(original_words, index)
            if target and not _word_present(target, rewritten_words):
                hard.append(f"qualifier lost: '{word} {target}'")
        elif word in _SOFT_QUALIFIER_CUES:
            target = _next_content_word(original_words, index)
            if target and not _word_present(target, rewritten_words):
                soft.append(f"check wording after '{word}': '{target}' no longer appears")

    # Numbers written in words ("eleven" may become "11", but not "twelve").
    for word in sorted({w for w in original_words if w in _NUMBER_WORD_VALUES or w in _OTHER_NUMBER_WORDS}):
        if word in rewritten_words:
            continue
        value = _NUMBER_WORD_VALUES.get(word)
        if value is not None and str(value) in rewritten_numbers:
            continue
        soft.append(f"a number written in words changed: {word}")

    # Legal terms with distinct meanings must not be swapped.
    for term in _PROTECTED_TERMS:
        if term in original_words and term not in rewritten_words:
            soft.append(f"legal term '{term}' no longer appears (do not treat it as a synonym)")
    for term in _INTRODUCED_TERMS:
        if term in rewritten_words and term not in original_words:
            soft.append(f"rewrite introduces '{term}', which is not in the original")

    ratio = len(rewritten) / max(len(original), 1)
    if ratio < 0.4:
        soft.append("rewrite is much shorter than the original; details may be omitted")
    elif ratio > 3.0:
        soft.append("rewrite is much longer than the original")
    return hard, soft


# --------------------------------------------------------------------------
# Per-section processing (shared by the quick endpoint and background jobs)
# --------------------------------------------------------------------------
def is_noisy(piece):
    """True for scan garbage (library stamps, OCR junk): too few real letters/words."""
    letters = sum(c.isalpha() for c in piece)
    if len(piece) < 40 or letters / max(len(piece), 1) < 0.6:
        return True
    words = re.findall(r"[A-Za-z]{2,}", piece)
    if len(words) < 6:
        return True
    common = sum(1 for w in words if w.lower() in _COMMON_WORDS)
    return common / len(words) < 0.15


_COMMON_WORDS = {"the", "of", "and", "to", "in", "a", "that", "is", "shall", "be", "by", "for", "on",
                 "or", "any", "with", "as", "at", "this", "which", "it", "his", "her", "not", "are",
                 "was", "from", "an", "have", "has", "will", "all", "such", "may", "under"}


def process_section(index, original, rewrite_fn):
    """Rewrite one section with the safety checks; never raises."""
    if is_noisy(original):
        return {"index": index, "original": original, "simplified": original,
                "status": "skipped_noisy",
                "notes": ["this part looks like scan noise or a non-text fragment, so it was not rewritten"],
                "glossary": []}
    final, status, notes = original, "kept_original", []
    for strictness in (0, 1):
        try:
            candidate = (rewrite_fn(original, strictness) or "").strip()
        except Exception as error:
            notes = [f"rewrite step failed: {str(error)[:80]}"]
            break
        hard, soft = check_rewrite(original, candidate)
        if not hard:
            final = candidate
            status = "needs_review" if soft else "checks_passed"
            notes = soft
            break
        notes = hard
    if status == "kept_original":
        notes = ["rewrite did not pass the safety checks, so the original text is shown: "
                 + "; ".join(notes)]
    return {"index": index, "original": original, "simplified": final, "status": status,
            "notes": notes, "glossary": find_glossary_terms(original)}



_LEGALESE = re.compile(
    r"\b(?:shall|whereas|hereby|herein|hereinafter|hereto|thereof|thereto|therein|aforesaid|"
    r"aforementioned|notwithstanding|lessor|lessee|licensor|licensee|indemnif\w+|forthwith|"
    r"per annum|per mensem|inter alia|ipso facto|viz|covenant|demise|ejectment|deponent|"
    r"witnesseth|pursuant|provided that|in lieu of|whereof|wheresoever|hereunder)\b", re.IGNORECASE)


def needs_modernizing(piece):
    """False for text that is already plain, modern English (nothing to gain from a rewrite)."""
    if MODE == "full":
        return True
    if _LEGALESE.search(piece):
        return True
    sentences = [x for x in re.split(r"(?<=[.;:?!])\s+", piece) if x.strip()]
    avg = len(piece.split()) / max(len(sentences), 1)
    return avg > 40          # very long sentences are worth breaking up



# ---- speed: remember model outputs on disk (a repeat run of the same document is instant) -------------
import hashlib
import json
import threading

_CACHE_VERSION = "v5"          # change when the rewrite prompt changes
_CACHE_FILE = os.getenv("MODERNIZE_CACHE_FILE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models", "modernize_cache.json"))
_CACHE_ON = os.getenv("MODERNIZE_CACHE", "1") != "0"
_cache = None
_cache_lock = threading.Lock()


def _cache_key(text, strictness):
    return hashlib.sha1(f"{_CACHE_VERSION}|{int(bool(strictness))}|{text}".encode("utf-8")).hexdigest()


def _cache_load():
    global _cache
    if _cache is None:
        try:
            with open(_CACHE_FILE, encoding="utf-8") as handle:
                _cache = json.load(handle)
        except Exception:
            _cache = {}
    return _cache


def _cache_save():
    try:
        os.makedirs(os.path.dirname(_CACHE_FILE), exist_ok=True)
        with open(_CACHE_FILE, "w", encoding="utf-8") as handle:
            json.dump(_cache, handle, ensure_ascii=False)
    except Exception as error:
        print(f"[WARN] Could not save the modernizer cache: {str(error)[:80]}")


def _looks_like_heading(piece):
    """Title pages, author lines and running titles: mostly capitalised names, almost no sentence words."""
    words = re.findall(r"[A-Za-z][A-Za-z'.-]*", piece)
    if len(words) < 4:
        return False
    capitalised = sum(1 for w in words if w[0].isupper())
    sentence_words = sum(1 for w in words if w.lower() in _COMMON_WORDS)
    return capitalised / len(words) > 0.6 and sentence_words / len(words) < 0.25


# Plain-word replacements used when the model rewrite fails the checks. Word-for-word only: no sentence is
# restructured, so numbers, negations and conditions cannot change.
_LIGHT_EDITS = [
    (r"hereinafter", "from here on"), (r"herein", "in this document"), (r"hereby", ""),
    (r"hereto", "to this document"), (r"thereof", "of it"), (r"thereto", "to it"), (r"therein", "in it"),
    (r"aforesaid|aforementioned", "mentioned above"), (r"forthwith", "immediately"),
    (r"notwithstanding", "despite"), (r"in lieu of", "instead of"), (r"per annum", "per year"),
    (r"per mensem", "per month"), (r"inter alia", "among other things"), (r"viz\.", "namely"),
    (r"shall", "must"),
]


# "No person shall ..." / "Nothing ... shall apply" / "Neither party shall ..." are prohibitions; "No person must ..."
# / "Nothing must apply" / "Neither party must ..." read as "nobody is obliged to", which changes the meaning.
_NEGATIVE_SUBJECT_SHALL = re.compile(r"\b(?:no|nothing|none|neither|nor|nobody|no one)\b[^.;:]*?\bshall\b", re.I)


def _light_edit(text):
    out = text
    for pattern, plain in _LIGHT_EDITS:
        if pattern == "shall" and _NEGATIVE_SUBJECT_SHALL.search(out):
            continue                     # keep "shall" as written in such text
        out = re.sub(r"(?<![A-Za-z])(?:%s)(?![A-Za-z])" % pattern, plain, out, flags=re.I)
    return re.sub(r" {2,}", " ", out).replace(" ,", ",")


def process_batch(items, batch_fn=None, single_fn=None):
    """items: [(index, text)]. Returns (results, model_sections_count). Never raises.
    Batch call first; failures get ONE strict retry (also batched); if the batch call itself
    errors (e.g. out of GPU memory) it falls back to one section at a time."""
    global BATCH_SIZE
    results = {}
    todo = []
    for index, original in items:
        if is_noisy(original):
            results[index] = process_section(index, original, None)      # skipped_noisy
        elif _looks_like_heading(original) or not needs_modernizing(original):
            results[index] = {"index": index, "original": original, "simplified": original,
                              "status": "already_plain",
                              "notes": ["already plain English, or a title/heading; kept as written"],
                              "glossary": find_glossary_terms(original)}
        else:
            todo.append((index, original))

    def attempt(batch, strictness):
        if not batch:
            return []
        # Reuse saved model outputs; only the rest goes to the model.
        if _CACHE_ON:
            with _cache_lock:
                cached = {i: _cache_load().get(_cache_key(t, strictness)) for i, (_, t) in enumerate(batch)}
            missing = [i for i, v in cached.items() if v is None]
            if len(missing) < len(batch):
                fresh = attempt_model([batch[i] for i in missing], strictness) if missing else []
                with _cache_lock:
                    for i, out in zip(missing, fresh):
                        if not isinstance(out, Exception) and out:
                            _cache_load()[_cache_key(batch[i][1], strictness)] = out
                    _cache_save()
                by_pos = dict(zip(missing, fresh))
                return [cached[i] if cached[i] is not None else by_pos[i] for i in range(len(batch))]
            outs = attempt_model(batch, strictness)
            with _cache_lock:
                for (_, t), out in zip(batch, outs):
                    if not isinstance(out, Exception) and out:
                        _cache_load()[_cache_key(t, strictness)] = out
                _cache_save()
            return outs
        return attempt_model(batch, strictness)

    def attempt_model(batch, strictness):
        if not batch:
            return []
        texts = [t for _, t in batch]
        global BATCH_SIZE
        if batch_fn is not None and len(batch) > 1 and BATCH_SIZE > 1:
            try:
                out = batch_fn(texts, strictness)
                if len(out) == len(texts):
                    return out
            except Exception as error:
                print(f"[WARN] Batched rewrite failed ({str(error)[:80]}); doing one section at a time.")
                BATCH_SIZE = 1
                try:
                    import torch
                    torch.cuda.empty_cache()
                except Exception:
                    pass
        outs = []
        for t in texts:
            try:
                outs.append(single_fn(t, strictness))
            except Exception as error:
                outs.append(RuntimeError(str(error)[:80]))
        return outs

    pending = list(todo)
    notes_for = {}
    for strictness in (0, 1):
        outs = attempt(pending, strictness)
        retry = []
        for (index, original), out in zip(pending, outs):
            if isinstance(out, Exception):
                notes_for[index] = [f"rewrite step failed: {out}"]
                continue
            hard, soft = check_rewrite(original, (out or "").strip())
            if not hard:
                results[index] = {"index": index, "original": original, "simplified": out.strip(),
                                  "status": "needs_review" if soft else "checks_passed",
                                  "notes": soft, "glossary": find_glossary_terms(original)}
            else:
                notes_for[index] = hard
                retry.append((index, original))
        pending = retry
    for index, original in pending:
        light = _light_edit(original)
        if light != original and not check_rewrite(original, light)[0]:
            results[index] = {"index": index, "original": original, "simplified": light,
                              "status": "needs_review",
                              "notes": ["the full rewrite failed the safety checks (" + "; ".join(notes_for.get(index, []))
                                        + "), so only old legal words were replaced (e.g. hereby, shall); "
                                        "sentences are unchanged"],
                              "glossary": find_glossary_terms(original)}
            continue
        results[index] = {"index": index, "original": original, "simplified": original,
                          "status": "kept_original",
                          "notes": ["rewrite did not pass the safety checks, so the original text is shown: "
                                    + "; ".join(notes_for.get(index, []))],
                          "glossary": find_glossary_terms(original)}
    for index, original in todo:                     # step failures that never produced text
        if index not in results:
            results[index] = {"index": index, "original": original, "simplified": original,
                              "status": "kept_original", "notes": notes_for.get(index, ["rewrite failed"]),
                              "glossary": find_glossary_terms(original)}
    return [results[i] for i, _ in items], len(todo)


def summarize(results, sections_total, truncated=False):
    counts = {s: sum(1 for r in results if r["status"] == s)
              for s in ("checks_passed", "needs_review", "kept_original", "skipped_noisy", "already_plain")}
    results = [r for r in results if r["status"] != "footnotes"]
    return {"sections_processed": len(results), "sections_total": sections_total,
            **counts, "truncated": truncated}


# --------------------------------------------------------------------------
# Main entry point
# --------------------------------------------------------------------------
def modernize_text(text, rewrite_fn=None, max_paragraphs=DEFAULT_MAX_PARAGRAPHS):
    """
    rewrite_fn(paragraph, strictness) -> str.   strictness 0 = normal, 1 = strict.
    Defaults to the loaded LLM (generate.rewrite_plain_language).
    """
    text = (text or "").strip()
    if len(text) < 20:
        raise ModernizeError("No readable text was found in the document.")
    if len(text) > MAX_CHARS:
        raise ModernizeError(
            f"Document text is too long ({len(text)} characters; the limit is {MAX_CHARS}). "
            "Upload a shorter extract."
        )
    if rewrite_fn is None:
        from modernize_llm import rewrite_one as rewrite_fn

    text, footnotes = split_footnotes(text)
    pieces = split_paragraphs(text)
    warnings = []
    truncated = len(pieces) > max_paragraphs
    if truncated:
        warnings.append(
            f"Only the first {max_paragraphs} of {len(pieces)} sections were processed to keep "
            "response time reasonable. Upload the remaining pages separately."
        )
        pieces = pieces[:max_paragraphs]

    results = [process_section(i, o, rewrite_fn) for i, o in enumerate(pieces, 1)]
    if footnotes and not truncated:
        results.append(footnote_section(len(results) + 1, footnotes))
    summary = summarize(results, len(split_paragraphs(text)), truncated)
    return {
        "simplified_text": "\n\n".join(r["simplified"] for r in results),
        "paragraphs": results,
        "summary": summary,
        "warnings": warnings,
        "disclaimer": DISCLAIMER,
    }


def modernize_file(data, filename, rewrite_fn=None, max_paragraphs=DEFAULT_MAX_PARAGRAPHS):
    text, method, report = extract_text_ex(data, filename)
    result = modernize_text(text, rewrite_fn=rewrite_fn, max_paragraphs=max_paragraphs)
    result["warnings"] = report + result["warnings"]
    result["extraction_method"] = method
    result["filename"] = filename
    return result
