# Legal AI Model — Setup & Run Order

## 1. Install (one time)

```bash
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
huggingface-cli login        # paste your HF token (needed for Llama 2 + IndicTrans2)
```

## 2. Put your documents in place

Copy every file from `NyayaSetu_documents.zip` into `data/raw/`.
Check `src/config.py`'s `DOCUMENT_MAP` — filenames there must match
exactly what's in `data/raw/`. Rename files or edit the map if they differ.

## 3. Run, in this exact order

```bash
python src/pull_hf_datasets.py     # pulls criminal law, constitution, RTI datasets
python src/ingest.py               # chunks everything into data/processed/all_chunks.jsonl
python src/build_index.py          # embeds + builds FAISS + BM25 (check the sanity test output!)
python src/train_classifier.py     # trains the complexity classifier
```

At this point, check `build_index.py`'s printed sanity-test results —
if the retrieved chunks for "landlord not returning deposit" look
irrelevant, fix `ingest.py`'s chunking regex for the offending
document before continuing.

## 4. Test the pipeline standalone

```bash
uvicorn src.api:app --reload --port 8000
```
POST to `http://localhost:8000/query`:
```json
{"question": "how do I file an RTI application", "language": "en"}
```

## 5. Integrate into the website

See `src/legal_engine_integration.py` for the exact code to paste into
`backend/app/services/legal_engine.py`. Copy this whole `src/` folder
into the website's backend (e.g. as `backend/app/ml/`), then follow
the numbered steps in that file's docstring.

## Upgrading domain classification (keyword → trained model)

The pipeline works out of the box with keyword-based domain routing.
To upgrade to a real trained classifier across all 4 domains:

```bash
python src/generate_domain_examples.py     # generates candidates, tagged with domain + complexity
python src/dedupe_candidates.py            # auto-removes near-duplicates, exports a CSV
# --> open data/raw/domain_examples_TO_REVIEW.csv in Excel/Google Sheets
#     set "keep" to 0 on anything off-topic, nonsensical, or mislabelled
#     (fix the domain/complexity cell directly for anything just mislabelled —
#      don't drop a question just because its label was wrong)
python src/csv_to_reviewed.py              # converts your reviewed CSV back to JSONL
python src/train_domain_classifier.py      # trains on the combined, cleaned dataset
```

This trains `models/domain_classifier.pkl`. `pipeline.py` automatically
uses it once present — if the classifier's confidence on a query is
below 0.55, it silently falls back to the keyword router, so a weak
or uncertain prediction never overrides a decent keyword match.

**Why this order is efficient:**
- Generation now tags complexity in the same LLM call as domain, so you
  get both labels from one pass instead of two.
- Dedup runs BEFORE you review, using embedding similarity — this can
  cut what you have to read by 30–40%, since the LLM tends to generate
  near-identical phrasings from similar chunks.
- Review happens in a spreadsheet, not raw JSON — skim the `question`
  column, flip `keep` to 0, done. Should take well under 30 minutes for
  ~500 candidates once deduped.
- Fixing a wrong label beats deleting the row — you keep the question,
  you just correct where it belongs.

## Before final integration — resolve with your teammate

`config.py`'s `DOMAIN_MAP_TO_WEBSITE` currently has PLACEHOLDER
mappings from our domain names (society_law, general_rights,
criminal_law, rti) to the website's existing domain names (tenant,
consumer, harassment, rti). Confirm real values with your teammate,
or update their DB seed data / DomainBadge component to use our
domain names directly instead.

## If something breaks

| Problem | Fix |
|---|---|
| `torch.cuda.is_available()` is False | Fix CUDA/driver install before anything else |
| Llama 2 access denied | `init_pipeline(use_fallback_llm=True)` uses Mistral-7B instead |
| Retrieval looks irrelevant | Chunking problem, not embedding problem — check `ingest.py` output |
| Out of VRAM | Confirm 4-bit quantisation is actually active in `generate.py` |
| `question_type` KeyError in classifier training | Print `criminal_law_qa.jsonl`'s first row, field names may differ |
