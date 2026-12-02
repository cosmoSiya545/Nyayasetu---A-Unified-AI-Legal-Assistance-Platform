from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class LegalInformationBase(BaseModel):
    domain: str
    title: str = Field(min_length=2, max_length=255)
    content: str = Field(min_length=2)
    section: Optional[str] = None
    jurisdiction: Optional[str] = None
    source_url: Optional[str] = None


class LegalInformationCreate(LegalInformationBase):
    pass


class LegalInformationUpdate(BaseModel):
    domain: Optional[str] = None
    title: Optional[str] = None
    content: Optional[str] = None
    section: Optional[str] = None
    jurisdiction: Optional[str] = None
    source_url: Optional[str] = None


class LegalInformationOut(LegalInformationBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class LegalDomainOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str] = None
