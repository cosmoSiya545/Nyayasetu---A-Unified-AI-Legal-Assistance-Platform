from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth.deps import require_admin
from app.database import get_db
from app.models.chat import MSG_ROLE_USER, Conversation, Message
from app.models.document import Document
from app.models.feedback import Feedback
from app.models.legal import LegalInformation
from app.models.portal import Portal
from app.models.user import User
from app.schemas.auth import UserOut
from app.schemas.document import DocumentOut
from app.schemas.legal import LegalInformationCreate, LegalInformationOut, LegalInformationUpdate
from app.schemas.portal import PortalCreate, PortalOut, PortalUpdate

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


# ---------------- Legal information management ----------------
@router.post("/legal-information", response_model=LegalInformationOut, status_code=201)
def create_legal_information(payload: LegalInformationCreate, db: Session = Depends(get_db)):
    info = LegalInformation(**payload.model_dump())
    db.add(info)
    db.commit()
    db.refresh(info)
    return info


@router.get("/legal-information", response_model=List[LegalInformationOut])
def admin_list_legal_information(db: Session = Depends(get_db)):
    return db.query(LegalInformation).order_by(LegalInformation.id.desc()).all()


@router.put("/legal-information/{info_id}", response_model=LegalInformationOut)
def update_legal_information(
    info_id: int, payload: LegalInformationUpdate, db: Session = Depends(get_db)
):
    info = db.query(LegalInformation).filter(LegalInformation.id == info_id).first()
    if not info:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Information not found.")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(info, key, value)
    db.commit()
    db.refresh(info)
    return info


@router.delete("/legal-information/{info_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_legal_information(info_id: int, db: Session = Depends(get_db)):
    info = db.query(LegalInformation).filter(LegalInformation.id == info_id).first()
    if not info:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Information not found.")
    db.delete(info)
    db.commit()
    return None


# ---------------- Portal management ----------------
@router.post("/portals", response_model=PortalOut, status_code=201)
def create_portal(payload: PortalCreate, db: Session = Depends(get_db)):
    portal = Portal(**payload.model_dump())
    db.add(portal)
    db.commit()
    db.refresh(portal)
    return portal


@router.get("/portals", response_model=List[PortalOut])
def admin_list_portals(db: Session = Depends(get_db)):
    return db.query(Portal).order_by(Portal.id.desc()).all()


@router.put("/portals/{portal_id}", response_model=PortalOut)
def update_portal(portal_id: int, payload: PortalUpdate, db: Session = Depends(get_db)):
    portal = db.query(Portal).filter(Portal.id == portal_id).first()
    if not portal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Portal not found.")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(portal, key, value)
    db.commit()
    db.refresh(portal)
    return portal


@router.delete("/portals/{portal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_portal(portal_id: int, db: Session = Depends(get_db)):
    portal = db.query(Portal).filter(Portal.id == portal_id).first()
    if not portal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Portal not found.")
    db.delete(portal)
    db.commit()
    return None


# ---------------- Users & documents (view) ----------------
@router.get("/users", response_model=List[UserOut])
def admin_list_users(db: Session = Depends(get_db)):
    return db.query(User).order_by(User.created_at.desc()).all()


@router.get("/documents", response_model=List[DocumentOut])
def admin_list_documents(db: Session = Depends(get_db)):
    return db.query(Document).order_by(Document.created_at.desc()).all()


# ---------------- Analytics ----------------
@router.get("/analytics")
def analytics(db: Session = Depends(get_db)):
    total_users = db.query(func.count(User.id)).scalar() or 0
    total_conversations = db.query(func.count(Conversation.id)).scalar() or 0
    total_queries = (
        db.query(func.count(Message.id)).filter(Message.role == MSG_ROLE_USER).scalar() or 0
    )
    total_documents = db.query(func.count(Document.id)).scalar() or 0
    total_feedback = db.query(func.count(Feedback.id)).scalar() or 0
    helpful = db.query(func.count(Feedback.id)).filter(Feedback.is_helpful.is_(True)).scalar() or 0
    not_helpful = (
        db.query(func.count(Feedback.id)).filter(Feedback.is_helpful.is_(False)).scalar() or 0
    )
    incorrect_flags = (
        db.query(func.count(Feedback.id))
        .filter(Feedback.incorrect_information_flag.is_(True))
        .scalar()
        or 0
    )

    domain_rows = (
        db.query(Conversation.domain, func.count(Conversation.id))
        .group_by(Conversation.domain)
        .all()
    )
    queries_by_domain = {(d or "unclassified"): c for d, c in domain_rows}
    most_used_domain = (
        max(queries_by_domain, key=queries_by_domain.get) if queries_by_domain else None
    )

    return {
        "total_users": total_users,
        "total_conversations": total_conversations,
        "total_queries": total_queries,
        "total_documents": total_documents,
        "total_feedback": total_feedback,
        "feedback_helpful": helpful,
        "feedback_not_helpful": not_helpful,
        "incorrect_information_flags": incorrect_flags,
        "queries_by_domain": queries_by_domain,
        "most_used_domain": most_used_domain,
    }
