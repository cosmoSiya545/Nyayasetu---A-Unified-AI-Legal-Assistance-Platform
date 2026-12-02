# Running the Website, Running the Model, and Connecting Them

Everything below was actually tested against your real `legal_helper-main`
codebase and this model build — not assumptions.

---

## Part 1 — Run the Website (as-is, with its placeholder logic)

This gets the site fully working with the OLD keyword-matching
placeholder, so you can see it functioning before touching the model.

### Backend
```bash
cd legal_helper-main/backend
python -m venv venv
venv\Scripts\activate                  # Windows
pip install -r requirements.txt

cp .env.example .env
```
Open `.env` and comment out the PostgreSQL line, uncomment the SQLite
line, so it reads:
```
# DATABASE_URL=postgresql+psycopg2://legal_user:legal_pass@localhost:5432/legal_platform
DATABASE_URL=sqlite:///./legal_platform.db
```
(PostgreSQL works too if you already have it running locally — SQLite
is just zero-setup, confirmed working.)

```bash
python seed.py                         # creates domains + demo users, confirmed working
uvicorn app.main:app --reload --port 8000
```
Confirm it's alive: open `http://localhost:8000/health` → `{"status":"ok"}`
API docs: `http://localhost:8000/docs`

### Frontend
```bash
cd legal_helper-main/frontend
cp .env.example .env                   # already points at localhost:8000, correct
npm install
npm run dev
```
Open the URL Vite prints (typically `http://localhost:5173`).

**Demo login (created by seed.py):**
- `demo@legalinfo.in` / `Demo@12345`
- Admin: `admin@legalinfo.in` / `Admin@12345`

At this point the site fully works, but every chat answer comes from
simple keyword matching against 12 seeded database entries — this is
the placeholder you're about to replace.

---

## Part 2 — Run the Model, Standalone (before touching the website)

```bash
cd final_build
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
huggingface-cli login
```

Put your documents (from `NyayaSetu_documents.zip`) into `data/raw/`,
matching filenames in `src/config.py`'s `DOCUMENT_MAP`.

```bash
python src/pull_hf_datasets.py
python src/ingest.py
python src/build_index.py          # check the printed sanity-test results
python src/train_classifier.py
uvicorn src.api:app --reload --port 8001    # NOTE: different port, 8000 is taken by the website
```

Test it directly:
```bash
curl -X POST http://localhost:8001/query -H "Content-Type: application/json" -d "{\"question\": \"how do I file an RTI application\", \"language\": \"en\"}"
```

Get a real answer back before moving to Part 3 — debugging is much
easier standalone than after integration.

---

## Part 3 — Integrate the Model Into the Website

This is the actual "connect the two projects" step.

1. **Copy your model code into the website's backend:**
```bash
cp -r final_build/src legal_helper-main/backend/app/ml
```
(You'll also need `final_build/models/` — the trained classifier and
FAISS index — copied to `legal_helper-main/backend/app/ml/models/`,
and `final_build/data/processed/` similarly, or update paths in
`config.py` to point wherever you keep them.)

2. **Merge dependencies** — append everything in `final_build/requirements.txt`
   to `legal_helper-main/backend/requirements.txt`, then reinstall:
```bash
cd legal_helper-main/backend
pip install -r requirements.txt
```

3. **Wire up startup loading** — open `legal_helper-main/backend/app/main.py`,
   find the existing:
```python
@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
```
   and change it to:
```python
@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    from app.ml.pipeline import init_pipeline
    init_pipeline(use_fallback_llm=False)
```

4. **Replace the placeholder** — open
   `legal_helper-main/backend/app/services/legal_engine.py`, and
   replace its `build_answer()` function with the version in
   `final_build/src/legal_engine_integration.py`. Add the two imports
   shown at the top of that file.

5. **Restart the backend.** First startup will be slow (loading 4-5
   models) — this is expected, not a bug. Subsequent requests are fast.

6. **Test through the actual website UI now** — log in, send a chat
   message, confirm the answer, citations, and complexity badge all
   render correctly (not just via curl this time).

---

## Two Things Already Fixed For You

- **Domain names**: the website's DB only knows `tenant`/`consumer`/
  `harassment`/`rti`/`general`. Your model predicts `society_law`/
  `general_rights`/`criminal_law`/`rti`. The integration snippet maps
  between them via `DOMAIN_MAP_TO_WEBSITE` — but this mapping is a
  **placeholder** (e.g. `society_law` → `tenant` is a stretch). Resolve
  the real mapping with your teammate, or better, ask them to update
  the seed data / `DOMAIN_LABELS` dict to use your actual domain names
  directly instead of forcing a fit.
- **Complexity format**: the website's badge component only styles
  exactly `"Low"`/`"Medium"`/`"High"`. Your classifier outputs
  `simple`/`medium`/`complex`. Already mapped via
  `COMPLEXITY_MAP_TO_WEBSITE` in the integration snippet — this one
  doesn't need a team discussion, it's just a format conversion.

## If Something Breaks

| Symptom | Likely cause |
|---|---|
| Backend hangs on startup | Model loading — normal, wait ~60-90s the first time |
| Port already in use | You have both the standalone model API (8001) and website backend (8000) running — that's fine, just don't collide ports |
| Complexity badge shows grey, not coloured | `COMPLEXITY_MAP_TO_WEBSITE` not applied — check `legal_engine.py` uses the mapped value, not the raw classifier output |
| Domain badge shows nothing / wrong colour | Same issue, but for `DOMAIN_MAP_TO_WEBSITE` |
| `ModuleNotFoundError` for torch/transformers etc. | requirements weren't merged into the website's backend — re-run `pip install -r requirements.txt` in `legal_helper-main/backend` |
| CORS error in browser console | Confirm `frontend/.env`'s `VITE_API_URL` matches whatever port your integrated backend is actually running on |
