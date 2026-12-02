"""Document text extraction and rule-based simplification (no AI/ML)."""
import os
from typing import Tuple

# Plain-language substitutions for common legalese (deterministic dictionary).
LEGALESE_MAP = {
    "hereinafter": "from now on",
    "heretofore": "until now",
    "hereinbefore": "earlier in this document",
    "aforesaid": "mentioned above",
    "aforementioned": "mentioned above",
    "whereas": "since",
    "hereby": "by this document",
    "herein": "in this document",
    "hereto": "to this document",
    "thereof": "of it",
    "therein": "in it",
    "thereto": "to it",
    "notwithstanding": "despite",
    "pursuant to": "under",
    "in accordance with": "as per",
    "shall": "must",
    "commence": "start",
    "terminate": "end",
    "prior to": "before",
    "subsequent to": "after",
    "in the event that": "if",
    "for the purpose of": "to",
    "with respect to": "about",
    "lessor": "landlord",
    "lessee": "tenant",
    "indemnify": "protect from loss",
    "covenant": "promise",
    "stipulate": "clearly state",
    "wherein": "in which",
    "forthwith": "immediately",
}

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".png", ".jpg", ".jpeg"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg"}


def get_extension(filename: str) -> str:
    return os.path.splitext(filename)[1].lower()


def is_supported(filename: str) -> bool:
    return get_extension(filename) in SUPPORTED_EXTENSIONS


def extract_text(path: str, filename: str) -> Tuple[str, str]:
    """Return (extracted_text, status_note) for a stored file."""
    ext = get_extension(filename)
    try:
        if ext == ".txt":
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read(), "EXTRACTED"
        if ext == ".pdf":
            from pypdf import PdfReader

            reader = PdfReader(path)
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
            return text.strip(), "EXTRACTED"
        if ext == ".docx":
            import docx

            document = docx.Document(path)
            text = "\n".join(p.text for p in document.paragraphs)
            return text.strip(), "EXTRACTED"
        if ext in IMAGE_EXTENSIONS:
            # Image text extraction is out of scope for this build (no OCR/AI).
            return (
                "[Image uploaded. Automatic text extraction from images is not enabled in this "
                "version. Please paste the document text or upload a PDF/DOCX/TXT file.]",
                "UPLOADED",
            )
    except Exception as exc:  # pragma: no cover - defensive
        return (f"[Could not read the document: {exc}]", "UPLOADED")

    return "[Unsupported file type.]", "UPLOADED"


def _split_sentences(text: str):
    import re

    parts = re.split(r"(?<=[.;:])\s+", text)
    return [p.strip() for p in parts if p.strip()]


def simplify_text(text: str) -> str:
    """Rewrite legalese into plainer language using deterministic rules."""
    if not text or not text.strip():
        return "There is no readable text to simplify."

    simplified = text
    # Case-insensitive phrase/word replacement.
    import re

    for term, plain in LEGALESE_MAP.items():
        simplified = re.sub(rf"\b{re.escape(term)}\b", plain, simplified, flags=re.IGNORECASE)

    # Break very long sentences into shorter lines for readability.
    sentences = _split_sentences(simplified)
    readable = []
    for sentence in sentences:
        words = sentence.split()
        if len(words) > 28:
            mid = len(words) // 2
            readable.append(" ".join(words[:mid]) + " …")
            readable.append("… " + " ".join(words[mid:]))
        else:
            readable.append(sentence)

    body = "\n".join(f"- {line}" for line in readable[:60])
    return (
        "Plain-language summary (rule-based):\n\n"
        f"{body}\n\n"
        "Note: This is a simplified rewording to aid understanding and may omit legal nuance. "
        "Always refer to the original document and consult a professional for advice."
    )
