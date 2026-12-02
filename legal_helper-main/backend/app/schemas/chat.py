from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class CitationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    statute_name: str
    section: Optional[str] = None
    jurisdiction: Optional[str] = None
    source_url: Optional[str] = None
    snippet: Optional[str] = None


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    role: str
    content: str
    complexity: Optional[str] = None
    domain: Optional[str] = None
    created_at: datetime
    citations: List[CitationOut] = []


class MessageCreate(BaseModel):
    content: str = Field(min_length=3, max_length=4000)


class ConversationCreate(BaseModel):
    # Optional first question; if provided, an assistant answer is generated.
    content: Optional[str] = Field(default=None, max_length=4000)
    domain: Optional[str] = None


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    domain: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ConversationDetail(ConversationOut):
    messages: List[MessageOut] = []


class ConversationSummary(ConversationOut):
    message_count: int = 0
    last_message: Optional[str] = None
