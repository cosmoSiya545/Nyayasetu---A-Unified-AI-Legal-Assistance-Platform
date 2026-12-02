from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class FeedbackCreate(BaseModel):
    message_id: Optional[int] = None
    is_helpful: Optional[bool] = None
    rating: Optional[int] = Field(default=None, ge=1, le=5)
    incorrect_information_flag: bool = False
    comment: Optional[str] = Field(default=None, max_length=2000)


class FeedbackOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    message_id: Optional[int] = None
    is_helpful: Optional[bool] = None
    rating: Optional[int] = None
    incorrect_information_flag: bool
    comment: Optional[str] = None
    created_at: datetime
