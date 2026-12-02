from sqlalchemy import Column, Integer, String, Text
from sqlalchemy import JSON

from app.database import Base


class Portal(Base):
    __tablename__ = "portals"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    domain = Column(String(50), nullable=False, index=True)
    description = Column(Text, nullable=True)
    url = Column(String(500), nullable=True)
    steps = Column(JSON, nullable=True, default=list)              # JSON/JSONB list of steps
    required_documents = Column(JSON, nullable=True, default=list)  # JSON/JSONB list of docs
