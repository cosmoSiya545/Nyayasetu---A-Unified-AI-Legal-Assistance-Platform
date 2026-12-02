from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class PortalBase(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    domain: str
    description: Optional[str] = None
    url: Optional[str] = None
    steps: List[str] = []
    required_documents: List[str] = []


class PortalCreate(PortalBase):
    pass


class PortalUpdate(BaseModel):
    name: Optional[str] = None
    domain: Optional[str] = None
    description: Optional[str] = None
    url: Optional[str] = None
    steps: Optional[List[str]] = None
    required_documents: Optional[List[str]] = None


class PortalOut(PortalBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
