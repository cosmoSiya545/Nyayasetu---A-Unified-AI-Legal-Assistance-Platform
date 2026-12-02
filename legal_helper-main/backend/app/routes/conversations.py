import re
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.database import get_db
from app.models.chat import (
    MSG_ROLE_SYSTEM,
    MSG_ROLE_USER,
    Citation,
    Conversation,
    Message,
)
from app.models.user import User
from app.schemas.chat import (
    ConversationCreate,
    ConversationDetail,
    ConversationSummary,
    MessageCreate,
    MessageOut,
)
from app.services.legal_engine import build_answer, classify_domain

router = APIRouter(prefix="/conversations", tags=["conversations"])


# Words that point back at the previous answer ("explain that more simply", "what about the penalty?").
_FOLLOWUP_WORDS = {
    "that", "this", "it", "its", "those", "these", "they", "them", "above", "earlier", "previous",
    "again", "more", "simpler", "simply", "briefly", "shorter", "elaborate", "explain", "details",
    "detail", "example", "why", "also", "further", "else",
}
_FOLLOWUP_PHRASES = ("what about", "and what", "how so", "tell me more", "go on")


# Names that make a message a topic of its own ("explain the RTI filing process"), so it is NOT a follow-up.
_ANCHOR_RE = re.compile(
    r"\b(rti|right to information|information officer|pio|landlord|tenant|tenancy|rent|licen[cs]e|eviction|"
    r"consumer|seller|refund|defective|posh|harassment|internal committee|icc|employer|workplace)\b")
_HI_FOLLOWUP = ("इसके", "इसका", "इसकी", "इसमें", "उसके", "उसका", "और", "बताइए", "बताओ", "समझाइए", "क्यों", "फिर", "यह", "इस", "वह")
_HI_ANCHORS = ("आरटीआई", "सूचना का अधिकार", "मकान मालिक", "किराय", "उपभोक्ता", "उत्पीड़न", "नियोक्ता", "शिकायत समिति")


def _looks_like_followup(content: str) -> bool:
    """A short message that refers back to the previous answer instead of asking a new question."""
    text = content.strip()
    deva = re.findall(r"[\u0900-\u097F]+", text)
    latin = re.findall(r"[a-z']+", text.lower())
    if deva and len(deva) > len(latin):                 # a Hindi message
        if len(deva) > 8 or any(a in text for a in _HI_ANCHORS):
            return False
        return any(w in _HI_FOLLOWUP for w in deva)
    words = latin
    if not words or len(words) > 8:
        return False
    lowered = " ".join(words)
    has_cue = any(w in _FOLLOWUP_WORDS for w in words) or any(p in lowered for p in _FOLLOWUP_PHRASES)
    if not has_cue:
        return False
    # Naming its own legal topic ("explain the RTI filing process") makes it a new question.
    if _ANCHOR_RE.search(lowered):
        return False
    # No topic named: clearly a follow-up when nothing else matches a domain, or when it is very short
    # ("what about appeals?", "what about the penalty?").
    return classify_domain(content) == "general" or len(words) <= 4


def _previous_user_question(conversation: Conversation):
    """The most recent real question, skipping earlier follow-ups so chains of follow-ups keep their anchor."""
    for m in reversed(conversation.messages):
        if m.role == MSG_ROLE_USER and not _looks_like_followup(m.content):
            return m.content
    return None


def _generate_reply(db: Session, conversation: Conversation, content: str) -> Message:
    """Persist the user's message, build a static answer, persist it with citations."""
    # Look at the history BEFORE adding this message, so "previous" means the earlier question.
    previous = _previous_user_question(conversation)
    query, context_note = content, None
    if previous and _looks_like_followup(content):
        query = f"{previous} {content}"
        context_note = previous

    user_msg = Message(conversation_id=conversation.id, role=MSG_ROLE_USER, content=content)
    db.add(user_msg)
    db.flush()

    result = build_answer(db, query, conversation.domain)
    if context_note:
        shown = context_note if len(context_note) <= 120 else context_note[:117] + "..."
        result["answer"] = f"*Answering in the context of your earlier question: \"{shown}\"*\n\n" + result["answer"]
    if not conversation.domain and result["domain"] != "general":
        conversation.domain = result["domain"]

    assistant_msg = Message(
        conversation_id=conversation.id,
        role=MSG_ROLE_SYSTEM,
        content=result["answer"],
        complexity=result["complexity"],
        domain=result["domain"],
    )
    db.add(assistant_msg)
    db.flush()

    for c in result["citations"]:
        db.add(Citation(message_id=assistant_msg.id, **c))

    db.commit()
    db.refresh(user_msg)
    db.refresh(assistant_msg)
    return user_msg, assistant_msg


def _get_owned_conversation(db: Session, conv_id: int, user: User) -> Conversation:
    conv = db.query(Conversation).filter(Conversation.id == conv_id).first()
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    if conv.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed.")
    return conv


@router.post("", response_model=ConversationDetail, status_code=status.HTTP_201_CREATED)
def create_conversation(
    payload: ConversationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    title = (payload.content or "New conversation").strip()
    if len(title) > 60:
        title = title[:57] + "..."
    conv = Conversation(user_id=current_user.id, title=title, domain=payload.domain)
    db.add(conv)
    db.commit()
    db.refresh(conv)

    if payload.content and payload.content.strip():
        _generate_reply(db, conv, payload.content.strip())
        db.refresh(conv)
    return conv


@router.get("", response_model=List[ConversationSummary])
def list_conversations(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    convs = (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )
    summaries = []
    for conv in convs:
        msgs = conv.messages
        last = msgs[-1].content if msgs else None
        if last and len(last) > 120:
            last = last[:117] + "..."
        summaries.append(
            ConversationSummary(
                id=conv.id,
                title=conv.title,
                domain=conv.domain,
                created_at=conv.created_at,
                updated_at=conv.updated_at,
                message_count=len(msgs),
                last_message=last,
            )
        )
    return summaries


@router.get("/{conv_id}", response_model=ConversationDetail)
def get_conversation(
    conv_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return _get_owned_conversation(db, conv_id, current_user)


@router.delete("/{conv_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conv_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    conv = _get_owned_conversation(db, conv_id, current_user)
    db.delete(conv)
    db.commit()
    return None


@router.post("/{conv_id}/messages", response_model=List[MessageOut])
def add_message(
    conv_id: int,
    payload: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = _get_owned_conversation(db, conv_id, current_user)
    user_msg, assistant_msg = _generate_reply(db, conv, payload.content.strip())
    return [user_msg, assistant_msg]
