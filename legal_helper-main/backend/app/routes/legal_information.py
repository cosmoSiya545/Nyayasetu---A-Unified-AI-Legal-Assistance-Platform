from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.database import get_db
from app.models.legal import LegalDomain, LegalInformation
from app.models.user import User
from app.schemas.legal import LegalDomainOut, LegalInformationOut

router = APIRouter(prefix="/legal-information", tags=["legal-information"])


@router.get("/domains", response_model=List[LegalDomainOut])
def list_domains(db: Session = Depends(get_db)):
    return db.query(LegalDomain).order_by(LegalDomain.id).all()


@router.get("/search", response_model=List[LegalInformationOut])
def search_legal_information(
    q: str = Query(..., min_length=1),
    domain: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(LegalInformation)
    if domain:
        query = query.filter(LegalInformation.domain == domain)
    like = f"%{q}%"
    query = query.filter(
        or_(LegalInformation.title.ilike(like), LegalInformation.content.ilike(like))
    )
    return query.order_by(LegalInformation.domain).all()


@router.get("", response_model=List[LegalInformationOut])
def list_legal_information(
    domain: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(LegalInformation)
    if domain:
        query = query.filter(LegalInformation.domain == domain)
    return query.order_by(LegalInformation.domain, LegalInformation.title).all()


@router.get("/{info_id}", response_model=LegalInformationOut)
def get_legal_information(
    info_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    info = db.query(LegalInformation).filter(LegalInformation.id == info_id).first()
    if not info:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Information not found.")
    return info
