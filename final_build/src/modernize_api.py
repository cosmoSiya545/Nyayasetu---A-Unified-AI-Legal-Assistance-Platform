"""
HTTP endpoints for document modernization.

Quick (short documents, waits for the answer):
  POST /modernize/text   JSON  {"text": "...", "max_paragraphs": 12}
  POST /modernize        multipart form: file=<pdf|docx|txt|png|jpg>

Background jobs (any length; this is what the website uses):
  POST /modernize/jobs/text   JSON {"text": "..."}              -> {"job_id": ...}
  POST /modernize/jobs        multipart form: file=...          -> {"job_id": ...}
  GET  /modernize/jobs/{id}   -> progress + all sections finished so far
  POST /modernize/jobs/{id}/cancel

Jobs run one at a time on a background thread, section by section, so a 50-page
document needs no splitting and no request ever waits for the whole thing.
Jobs live in memory: restarting this service forgets them.
"""
import threading
import time
import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from modernize import (DEFAULT_MAX_PARAGRAPHS, DISCLAIMER, JOB_MAX_CHARS, JOB_MAX_SECTIONS,
                       ModernizeError, _clean, extract_text_ex, footnote_section, is_noisy,
                       modernize_file, modernize_text, process_batch, process_section, split_footnotes,
                       split_paragraphs, summarize)

router = APIRouter()
_JOBS = {}
_JOBS_LOCK = threading.Lock()
_GPU_LOCK = threading.Lock()          # one job rewrites at a time
_KEEP_JOBS = 20


class ModernizeTextRequest(BaseModel):
    text: str
    max_paragraphs: int = DEFAULT_MAX_PARAGRAPHS


@router.post("/modernize/text")
def modernize_text_endpoint(body: ModernizeTextRequest):
    try:
        return modernize_text(body.text, max_paragraphs=max(1, min(body.max_paragraphs, 30)))
    except ModernizeError as error:
        raise HTTPException(status_code=error.status, detail=str(error))


# ---------------------------------------------------------------- jobs
def _run_job(job_id, pieces, footnotes=""):
    import modernize
    from modernize_llm import rewrite_batch, rewrite_one
    job = _JOBS[job_id]
    with _GPU_LOCK:
        job["state"] = "running"
        job["started"] = time.time()
        i = 0
        try:
            while i < len(pieces):
                if job["cancel"]:
                    job["state"] = "cancelled"
                    break
                # Take pieces until BATCH_SIZE of them actually need the model: sections that are skipped (noise,
                # already plain, headings) cost nothing, so they must not use up the batch.
                size = modernize.BATCH_SIZE
                j, need = i, 0
                while j < len(pieces) and need < size:
                    p = pieces[j]
                    if not (modernize.is_noisy(p) or modernize._looks_like_heading(p) or not modernize.needs_modernizing(p)):
                        need += 1
                    j += 1
                chunk = pieces[i:j]
                began = time.time()
                results, model_count = process_batch(
                    [(i + k + 1, p) for k, p in enumerate(chunk)], rewrite_batch, rewrite_one)
                if model_count:      # sections that took no model time must not skew the estimate
                    job["rewrite_seconds"] += time.time() - began
                    job["rewrite_count"] += model_count
                job["results"].extend(results)
                i += len(chunk)
                job["done"] = i
            else:
                job["state"] = "finished"
                if footnotes:
                    job["results"].append(footnote_section(len(pieces) + 1, footnotes))
        except Exception as error:
            # Without this the thread died, the job stayed "running" for ever and the website polled for ever.
            print(f"[WARN] Modernizer job {job_id} stopped by an error: {error}")
            job["state"] = "failed"
            job["warnings"].append(f"Processing stopped by an error after {job['done']} of {job['total']} "
                                   "sections. Please try again.")
        job["finished"] = time.time()


def _start_job(text, extraction_method=None, report=None):
    text, footnotes = split_footnotes(text or "")
    text = _clean(text)
    if len(text) < 20:
        raise ModernizeError("No readable text was found in the document.")
    if len(text) > JOB_MAX_CHARS:
        raise ModernizeError(f"Document text is too long ({len(text)} characters; the limit is "
                             f"{JOB_MAX_CHARS}).", status=413)
    pieces = split_paragraphs(text)
    warnings = list(report or [])
    if len(pieces) > JOB_MAX_SECTIONS:
        warnings.append(f"Only the first {JOB_MAX_SECTIONS} of {len(pieces)} sections were processed.")
        pieces = pieces[:JOB_MAX_SECTIONS]
    job_id = uuid.uuid4().hex[:12]
    with _JOBS_LOCK:
        for old in sorted(_JOBS, key=lambda k: _JOBS[k]["created"])[:-_KEEP_JOBS]:
            _JOBS.pop(old, None)
        _JOBS[job_id] = {"state": "queued", "total": len(pieces), "done": 0, "results": [],
                         "cancel": False, "created": time.time(), "warnings": warnings,
                         "rewrite_seconds": 0.0, "rewrite_count": 0,
                         "extraction_method": extraction_method}
    threading.Thread(target=_run_job, args=(job_id, pieces, footnotes if len(pieces) <= JOB_MAX_SECTIONS else ""), daemon=True).start()
    return {"job_id": job_id, "sections_total": len(pieces)}


@router.post("/modernize/jobs/text")
def start_text_job(body: ModernizeTextRequest):
    try:
        return _start_job(body.text, "text")
    except ModernizeError as error:
        raise HTTPException(status_code=error.status, detail=str(error))


@router.get("/modernize/jobs/{job_id}")
def job_status(job_id: str):
    job = _JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Unknown job (the model service may have restarted).")
    results = list(job["results"])
    # ETA only once a few real rewrites are timed (the first sections can be skipped noise).
    per_section = job["rewrite_seconds"] / job["rewrite_count"] if job["rewrite_count"] >= 3 else None
    eta = int(per_section * (job["total"] - job["done"])) if per_section and job["state"] == "running" else None
    return {
        "state": job["state"], "done": job["done"], "total": job["total"], "eta_seconds": eta,
        "paragraphs": results,
        "summary": summarize(results, job["total"]),
        "warnings": job["warnings"], "disclaimer": DISCLAIMER,
        "extraction_method": job["extraction_method"],
    }


@router.post("/modernize/jobs/{job_id}/cancel")
def cancel_job(job_id: str):
    job = _JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Unknown job.")
    job["cancel"] = True
    return {"ok": True}


try:
    import multipart  # noqa: F401  (python-multipart)
    from fastapi import File, UploadFile

    @router.post("/modernize")
    def modernize_file_endpoint(file: UploadFile = File(...), max_paragraphs: int = DEFAULT_MAX_PARAGRAPHS):
        try:
            return modernize_file(file.file.read(), file.filename,
                                  max_paragraphs=max(1, min(max_paragraphs, 30)))
        except ModernizeError as error:
            raise HTTPException(status_code=error.status, detail=str(error))

    @router.post("/modernize/jobs")
    def start_file_job(file: UploadFile = File(...)):
        try:
            text, method, report = extract_text_ex(file.file.read(), file.filename)
            return _start_job(text, method, report)
        except ModernizeError as error:
            raise HTTPException(status_code=error.status, detail=str(error))
except ImportError:
    print("[WARN] python-multipart is not installed: file upload to the modernizer is disabled. "
          "Run: pip install python-multipart")
