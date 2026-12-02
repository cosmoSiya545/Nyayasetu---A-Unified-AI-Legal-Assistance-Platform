from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.database import get_db
from app.models.bookmark import Bookmark
from app.models.chat import Conversation, Message
from app.models.user import User
from app.schemas.bookmark import BookmarkCreate, BookmarkDetail, BookmarkOut
from app.schemas.chat import CitationOut

router = APIRouter(prefix="/bookmarks", tags=["bookmarks"])


@router.post("", response_model=BookmarkOut, status_code=status.HTTP_201_CREATED)
def create_bookmark(
    payload: BookmarkCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    msg = db.query(Message).filter(Message.id == payload.message_id).first()
    if not msg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found.")
    existing = (
        db.query(Bookmark)
        .filter(Bookmark.user_id == current_user.id, Bookmark.message_id == payload.message_id)
        .first()
    )
    if existing:
        return existing
    bookmark = Bookmark(user_id=current_user.id, message_id=payload.message_id)
    db.add(bookmark)
    db.commit()
    db.refresh(bookmark)
    return bookmark


@router.get("", response_model=List[BookmarkDetail])
def list_bookmarks(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bookmarks = (
        db.query(Bookmark)
        .filter(Bookmark.user_id == current_user.id)
        .order_by(Bookmark.created_at.desc())
        .all()
    )
    details = []
    for bm in bookmarks:
        msg = bm.message
        if not msg:
            continue
        conv = db.query(Conversation).filter(Conversation.id == msg.conversation_id).first()
        details.append(
            BookmarkDetail(
                id=bm.id,
                message_id=bm.message_id,
                created_at=bm.created_at,
                content=msg.content,
                complexity=msg.complexity,
                domain=conv.domain if conv else None,
                conversation_id=msg.conversation_id,
                citations=[CitationOut.model_validate(c) for c in msg.citations],
            )
        )
    return details


@router.delete("/{bookmark_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_bookmark(
    bookmark_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    bm = db.query(Bookmark).filter(Bookmark.id == bookmark_id).first()
    if not bm:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bookmark not found.")
    if bm.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed.")
    db.delete(bm)
    db.commit()
    return None
