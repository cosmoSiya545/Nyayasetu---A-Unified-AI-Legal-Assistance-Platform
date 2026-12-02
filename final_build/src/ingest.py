"""
Step 2 — Ingest every PDF/DOCX + every pulled HF dataset into one
consistent chunked JSONL format, tagged with domain + source metadata.

Run: python src/ingest.py
"""
try:
    import fitz  # PyMuPDF, used when Windows allows its DLL
except ImportError:
    fitz = None

from pypdf import PdfReader
import json
import re
import os
from docx import Document as DocxDocument
from config import RAW_DIR, PROCESSED_DIR, DOCUMENT_MAP, HF_DATASETS, SOURCE_URLS


def extract_text_from_pdf(filepath):
    if fitz is not None:
        doc = fitz.open(filepath)
        try:
            return "\n".join(page.get_text() for page in doc)
        finally:
            doc.close()

    # Fallback when Windows Application Control blocks PyMuPDF.
    reader = PdfReader(filepath)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def extract_text_from_docx(filepath):
    doc = DocxDocument(filepath)
    return "\n".join(p.text for p in doc.paragraphs)


def _section_label(text):
    """Return the leading legal heading when one is available."""
    match = re.match(
        r"\s*((?:Section\s+)?\d+[A-Za-z]?(?:\s*\([^\n)]*\))?\.?[^\n]{0,140})",
        text,
        flags=re.IGNORECASE,
    )
    return match.group(1).strip() if match else ""


def chunk_by_section(text, domain, source_name):
    # Splits on common legal section/article markers.
    # NOTE: inspect a few output chunks after running this — if a
    # particular document's headings don't match this pattern, adjust
    # the regex for that document specifically rather than globally.
    sections = re.split(r'\n(?=Section \d+|Article \d+|Chapter [IVXLC]+|\d+\.\s)', text)
    chunks = []
    for i, sec in enumerate(sections):
        cleaned = sec.strip()
        if len(cleaned) > 20:
            chunks.append({
                "text": cleaned,
                "domain": domain,
                "source": source_name,
                "section": _section_label(cleaned),
                "source_url": SOURCE_URLS.get(source_name, ""),
                "chunk_id": f"{source_name.replace(' ', '_')}_{i}"
            })
    return chunks


def ingest_file(filename, domain, source_name):
    filepath = os.path.join(RAW_DIR, filename)
    if not os.path.exists(filepath):
        print(f"  [SKIP] Not found: {filepath}")
        return []

    if filename.lower().endswith(".pdf"):
        text = extract_text_from_pdf(filepath)
    elif filename.lower().endswith(".docx"):
        text = extract_text_from_docx(filepath)
    else:
        print(f"  [SKIP] Unsupported file type: {filename}")
        return []

    chunks = chunk_by_section(text, domain, source_name)
    print(f"  {source_name}: {len(chunks)} chunks")
    return chunks


def adapt_hf_dataset(filename, domain, source_name, text_field="text"):
    filepath = os.path.join(RAW_DIR, filename)
    if not os.path.exists(filepath):
        print(f"  [SKIP] Not found: {filepath}")
        return []
    chunks = []
    with open(filepath, encoding="utf-8") as f:
        for i, line in enumerate(f):
            row = json.loads(line)
            text = row.get(text_field) or row.get("answer") or row.get("output") or row.get("question") or row.get("instruction") or str(row)
            chunks.append({
                "text": text,
                "domain": domain,
                "source": source_name,
                "section": "",
                "source_url": "",
                "chunk_id": f"{source_name.replace(' ', '_')}_{i}"
            })
    print(f"  {source_name}: {len(chunks)} chunks")
    return chunks


def main():
    all_chunks = []

    print("Ingesting official documents (PDF/DOCX)...")
    for filename, domain, source_name in DOCUMENT_MAP:
        all_chunks.extend(ingest_file(filename, domain, source_name))

    print("\nIngesting Hugging Face datasets...")
    for repo_id, domain, out_name in HF_DATASETS:
        source_name = repo_id.split("/")[-1]
        all_chunks.extend(adapt_hf_dataset(out_name, domain, source_name))

    out_path = os.path.join(PROCESSED_DIR, "all_chunks.jsonl")
    with open(out_path, "w", encoding="utf-8") as f:
        for c in all_chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    print(f"\nTotal chunks: {len(all_chunks)}")
    print(f"Saved to {out_path}")
    print("\n--- Sanity check: first 3 chunks ---")
    for c in all_chunks[:3]:
        print(f"[{c['domain']}] {c['source']}: {c['text'][:100]}...")


if __name__ == "__main__":
    main()
