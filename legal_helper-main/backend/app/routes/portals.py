from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.portal import Portal
from app.schemas.portal import PortalOut
from app.services.legal_engine import classify_domain

router = APIRouter(prefix="/portals", tags=["portals"])


@router.get("", response_model=List[PortalOut])
def list_portals(domain: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(Portal)
    if domain:
        query = query.filter(Portal.domain == domain)
    return query.order_by(Portal.domain, Portal.name).all()


@router.get("/route")
def route_to_portal(
    domain: Optional[str] = None,
    q: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    """Return the recommended portals for a domain or a free-text issue."""
    resolved = domain or (classify_domain(q) if q else None)
    query = db.query(Portal)
    if resolved and resolved != "general":
        query = query.filter(Portal.domain == resolved)
    portals = query.order_by(Portal.name).all()
    return {
        "domain": resolved or "general",
        "portals": [PortalOut.model_validate(p).model_dump() for p in portals],
    }
