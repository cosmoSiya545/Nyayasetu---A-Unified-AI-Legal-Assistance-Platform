from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict

from app.schemas.chat import CitationOut


class BookmarkCreate(BaseModel):
    message_id: int


class BookmarkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    message_id: int
    created_at: datetime


class BookmarkDetail(BaseModel):
    id: int
    message_id: int
    created_at: datetime
    content: str
    complexity: Optional[str] = None
    domain: Optional[str] = None
    conversation_id: int
    citations: List[CitationOut] = []
