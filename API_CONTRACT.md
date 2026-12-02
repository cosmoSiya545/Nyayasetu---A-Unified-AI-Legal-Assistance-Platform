# NyayaSetu Model Service: API Contract

For the frontend and backend teammates. Examples below are real output of the current code.

## 1. How the pieces fit

```
React frontend (5173) ──► Website backend (8000) ──► Model service (8001)
                           conversations.py            api.py in final_build/src
                           build_answer()  ── HTTP ──► POST /query
React frontend (5173) ──────────────────────────────► POST /modernize   (direct, CORS enabled)
```

- The **model service** is a separate program with its own venv (`final_build\venv`). Start it from `final_build\src`:
  `..\venv\Scripts\python.exe -m uvicorn api:app --reload --port 8001`
  (`run_server.bat` does not work on this laptop: Windows Device Guard blocks `uvicorn.exe`.)
- Wait for `Application startup complete` before using it. Startup takes about a minute because the models load once.
- The **website backend** keeps its own venv and never imports torch. If the model service is not running, the website falls back to its existing curated answers. Nothing crashes.
- **Demo order:** (1) model service, (2) website backend, (3) frontend.

---

## 2. Website backend integration (backend teammate, about 5 minutes)

1. Copy `ml_client.py` to `backend/app/services/ml_client.py`. It uses only the standard library, so there is nothing to install.
2. In `backend/app/services/legal_engine.py`, add one import and three lines at the top of `build_answer`. Everything else stays unchanged:

```python
from app.services.ml_client import ask_model_service          # NEW (with the other imports)

def build_answer(db: Session, query: str, domain: Optional[str] = None) -> Dict:
    ml_result = ask_model_service(query)                       # NEW
    if ml_result is not None:                                  # NEW
        return ml_result                                       # NEW
    # ... existing curated-engine code continues unchanged ...
```

`ask_model_service` returns exactly the shape `build_answer` already returns: `{domain, complexity, answer, citations}`. It also:
- maps the model's domain and complexity to the website's values (`tenant`/`consumer`/`harassment`/`rti`/`general`, and `Low`/`Medium`/`High`);
- keeps each citation to the five columns of the `Citation` model and clips them to the column lengths (PostgreSQL enforces them; SQLite does not);
- appends the official-portal link, a short note about how the answer was produced, and the disclaimer to the markdown `answer`, so the existing `AnswerBlock` renders it with **no frontend or database change**.

Optional environment variables: `ML_SERVICE_URL` (default `http://127.0.0.1:8001`), `ML_SERVICE_TIMEOUT` (default 180 seconds), `ML_SERVICE_ENABLED=false` (forces the old engine).

---

## 3. `POST /query`: legal question (used by the website backend)

Request (JSON): `{"question": "Is it mandatory to register a rent agreement in Maharashtra?", "language": "en"}`
`language`: `en` (default), `hi` or `ur`.

Response (abridged, real output):

```json
{
  "domain": "tenant",
  "complexity": "medium",
  "answer": "Yes. Under Section 55 of the Maharashtra Rent Control Act, 1999, an agreement for leave and licence or letting of premises ... must be in writing and registered under the Registration Act, 1908. The responsibility for getting the agreement registered is on the landlord. ...",
  "citations": [
    {
      "statute_name": "Maharashtra Rent Control Act 1999",
      "section": "55. Tenancy agreement to be compulsorily registered",
      "jurisdiction": "India",
      "source_url": "https://maharashtra.gov.in/Upload/PDF/THE_MAHARASHTRA_RENT_CONTROL_ACT.pdf",
      "snippet": "55. (1) Notwithstanding anything contained in this Act or any other law ..."
    }
  ],
  "verification": { "label": "EXTRACTIVE_PRIMARY_SOURCE", "score": 1.0, "supported": true },
  "portal_routing": {
    "title": "Maharashtra Rent Control Authority",
    "url": "https://rentcontrolact.maharashtra.gov.in/1021/Contact-Us",
    "guidance": "Use the contact directory to identify the Competent Authority ...",
    "alternative": { "title": "Maharashtra State Legal Services Authority", "url": "https://legalservices.maharashtra.gov.in/", "guidance": "..." }
  }
}
```

| Field | Values |
|---|---|
| `domain` | `tenant`, `consumer`, `harassment`, `rti`, plus `general_rights`, `society_law`, `criminal_law` for topics outside the four review domains (the website maps these to `general`) |
| `complexity` | `simple`, `medium`, `complex` (the website backend converts to Low/Medium/High) |
| `verification.label` | `EXTRACTIVE_PRIMARY_SOURCE`: answer written from the cited official provision. Otherwise the result of an automated consistency check |
| `verification.supported` | `false` means the service declined: `answer` is a safe "could not verify" message and `citations` is empty |
| `portal_routing` | Present only for the four review domains when the answer is supported |

Timing: answers from a recognised provision took 0.01 to 0.12 seconds in testing. Other questions use the language model, which is much slower (not yet measured; allow up to a minute). The first Hindi/Urdu request after the service starts loads the translation models and can take several minutes; after that, one Hindi question took about 25 seconds in testing.

---

## 4. `POST /modernize`: old legal document to plain language (frontend, direct call)

Request: `multipart/form-data` with `file` = `.pdf`, `.docx`, `.txt`, `.png`, `.jpg` or `.jpeg`, maximum 10 MB.
Optional query parameter `max_paragraphs` (default 12, maximum 30).

```js
const form = new FormData();
form.append("file", fileInput.files[0]);
const { data } = await axios.post(`${import.meta.env.VITE_MODEL_URL || "http://127.0.0.1:8001"}/modernize`, form);
```

Alternative for pasted text: `POST /modernize/text` with JSON `{"text": "...", "max_paragraphs": 12}`. Do not call it with hand-written JSON containing unescaped quotes.

Response (abridged, real output):

```json
{
  "simplified_text": "...all sections joined...",
  "paragraphs": [
    {
      "index": 4,
      "original": "The security deposit of Rs. 60,000 shall be refunded without interest ...",
      "simplified": "The security deposit of Rs. 60,000 shall be refunded without interest ...",
      "status": "kept_original",
      "notes": ["rewrite did not pass the safety checks, so the original text is shown: qualifier lost: 'without interest'"],
      "glossary": []
    }
  ],
  "summary": { "sections_processed": 4, "sections_total": 4, "checks_passed": 1, "needs_review": 2, "kept_original": 1, "truncated": false },
  "warnings": [],
  "disclaimer": "This is an automatically generated plain-language explanation ...",
  "extraction_method": "text",
  "filename": "sample_old_deed.txt"
}
```

`extraction_method` is one of `text`, `pdf_text`, `docx`, `ocr_pdf`, `ocr_image`.

**`status` per section, and how the UI should show it:**

| status | Meaning | Suggested display |
|---|---|---|
| `checks_passed` | Passed the automated checks (numbers, amounts, dates, negations, key qualifiers all kept). This is **not** a guarantee that the meaning is identical. | Neutral/green chip: "Automated checks passed" |
| `needs_review` | Rewrite kept, but a check raised a flag (listed in `notes`) | Amber chip: "Please review", with the `notes` listed |
| `kept_original` | The rewrite failed a safety check, so the **original text is shown unchanged** | Grey chip: "Original shown (rewrite failed safety checks)" |

UI requirements:
- Always show the `disclaimer` text on the page.
- Show `original` next to `simplified` (side by side or toggle). Never show only the rewrite.
- Show the `glossary` entries as small chips or tooltips. They come from a fixed dictionary, not the language model.
- If `summary.truncated` is true, show `warnings`.
- Do not label any section "verified" or "accurate".

**Errors** (HTTP status, then `detail`):
- `413`: file over 10 MB.
- `422`: unsupported type, unreadable file, no text found, text too long (30,000 characters), or a scanned file when OCR is not installed. `detail` is a human-readable string.
- Validation errors (for example a missing `file`) also return `422`, but `detail` is an array. Use `detail[0].msg`.
- Network error: show "The legal assistant service is not running".

Timing: roughly 2 to 3 seconds per section on the demo laptop (4 sections took about 10 seconds). Show a loading state.

---

## 5. `GET /health`

Returns `{"status": "ok"}` once the service is up.

---

## 6. Known limitations (state these honestly)

- Direct statutory answers cover specific provisions: RTI Act sections 3, 6, 7, 8, 19 and 20; Maharashtra Rent Control Act 15, 24 and 55; Consumer Protection Act 35 and 69; POSH Act 4, 6 and 9. Other questions use the language model and may be refused when no reliable source is found. A refusal is intended behaviour.
- The service gives legal **information**, not legal advice.
- Document modernization is a reading aid. The automated checks catch dropped numbers, lost negations and lost qualifiers like "without interest", but they cannot detect every change of meaning, which is why `needs_review` exists. Scanned documents need Tesseract OCR installed on the machine running the model service.
- The website's selected `domain` hint is not passed to the model service. It classifies the question itself.
- Not implemented: Neo4j knowledge graph, ChromaDB, LangChain/LlamaIndex, all-mpnet embeddings (the system uses InLegalBERT with FAISS and BM25), BERTScore evaluation.
