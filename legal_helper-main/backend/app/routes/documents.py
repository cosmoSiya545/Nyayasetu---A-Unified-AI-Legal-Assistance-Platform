import os
import uuid
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.config import settings
from app.database import get_db
from app.models.document import DOC_STATUS_SIMPLIFIED, Document
from app.models.user import User
from app.schemas.document import DocumentOut
from app.services.document_service import extract_text, is_supported, simplify_text
from app.services.ml_client import (format_job, get_modernize_job, start_modernize_job_file,
                                    start_modernize_job_text)

router = APIRouter(prefix="/documents", tags=["documents"])


def _get_owned_document(db: Session, doc_id: int, user: User) -> Document:
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    if doc.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed.")
    return doc


@router.post("/upload", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not file.filename or not is_supported(file.filename):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Allowed: PDF, DOCX, TXT, PNG, JPG.",
        )

    contents = await file.read()
    if len(contents) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File is too large. Maximum size is {settings.MAX_UPLOAD_MB} MB.",
        )

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    ext = os.path.splitext(file.filename)[1].lower()
    stored_name = f"{uuid.uuid4().hex}{ext}"
    stored_path = os.path.join(settings.UPLOAD_DIR, stored_name)
    with open(stored_path, "wb") as f:
        f.write(contents)

    text, doc_status = extract_text(stored_path, file.filename)
    doc = Document(
        user_id=current_user.id,
        original_filename=file.filename,
        storage_path=stored_path,
        document_text=text,
        status=doc_status,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@router.get("", response_model=List[DocumentOut])
def list_documents(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(Document)
        .filter(Document.user_id == current_user.id)
        .order_by(Document.created_at.desc())
        .all()
    )


# document id -> modernizer job id (in memory; a backend restart forgets running jobs)
_JOBS = {}


def _refresh_from_job(doc: Document, db: Session):
    job_id = _JOBS.get(doc.id)
    if doc.status != "PROCESSING":
        return
    if not job_id:
        # The backend restarted while a job was running: the job id is gone, so this document would
        # stay "PROCESSING" and the page would poll for ever.
        doc.status = "EXTRACTED"
        doc.simplified_text = (doc.simplified_text or "") + "\n\n(The website was restarted; please click Simplify again.)"
        db.commit()
        db.refresh(doc)
        return
    job = get_modernize_job(job_id)
    if job is None:  # model service restarted or unreachable
        doc.status = "EXTRACTED"
        doc.simplified_text = (doc.simplified_text or "") + "\n\n(The model service stopped; please click Simplify again.)"
        _JOBS.pop(doc.id, None)
    else:
        doc.simplified_text = format_job(job)
        if job["state"] in ("finished", "cancelled", "failed"):
            doc.status = DOC_STATUS_SIMPLIFIED
            if (job.get("extraction_method") or "") in ("pdf_text", "ocr_pdf", "ocr_image"):
                # show the cleaned text (no scan symbols/headers) in the Original pane
                doc.document_text = "\n\n".join(p["original"] for p in job.get("paragraphs", []))
            _JOBS.pop(doc.id, None)
    db.commit()
    db.refresh(doc)


@router.post("/{doc_id}/simplify", response_model=DocumentOut)
def simplify_document(
    doc_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    doc = _get_owned_document(db, doc_id, current_user)
    if doc.status == "PROCESSING" and doc.id in _JOBS:
        return doc  # already running: do not start a second job for the same document
    text = doc.document_text or ""
    # Images and scans have no usable extracted text here; the model service reads
    # them with OCR, so send it the original file instead.
    needs_ocr = doc.status == "UPLOADED" or len(text.strip()) < 40 or text.lstrip().startswith("[")
    # PDFs always go as the file: the model service cleans them page by page (headers,
    # footnotes, scan symbols), which is impossible from the flat text extracted at upload.
    send_file = needs_ocr or doc.original_filename.lower().endswith(".pdf")
    job_id, problem = None, None
    if send_file and doc.storage_path and os.path.exists(doc.storage_path):
        with open(doc.storage_path, "rb") as f:
            job_id, problem = start_modernize_job_file(f.read(), doc.original_filename)
    elif not needs_ocr:
        job_id, problem = start_modernize_job_text(text)
    if problem:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=problem)
    if job_id:
        _JOBS[doc.id] = job_id
        doc.status = "PROCESSING"
        doc.simplified_text = "Starting..."
    else:
        # Model service off or unreachable: fall back to the old rule-based rewording.
        doc.simplified_text = simplify_text(text)
        doc.status = DOC_STATUS_SIMPLIFIED
    db.commit()
    db.refresh(doc)
    return doc


@router.get("/{doc_id}", response_model=DocumentOut)
def get_document(
    doc_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    doc = _get_owned_document(db, doc_id, current_user)
    _refresh_from_job(doc, db)
    return doc


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    doc_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    doc = _get_owned_document(db, doc_id, current_user)
    try:
        if doc.storage_path and os.path.exists(doc.storage_path):
            os.remove(doc.storage_path)
    except OSError:
        pass
    db.delete(doc)
    db.commit()
    return None
