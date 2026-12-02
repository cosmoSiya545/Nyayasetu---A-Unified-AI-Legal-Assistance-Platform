from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base

# Status constants
DOC_STATUS_UPLOADED = "UPLOADED"
DOC_STATUS_EXTRACTED = "EXTRACTED"
DOC_STATUS_SIMPLIFIED = "SIMPLIFIED"


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    original_filename = Column(String(255), nullable=False)
    storage_path = Column(String(500), nullable=False)
    document_text = Column(Text, nullable=True)
    simplified_text = Column(Text, nullable=True)
    status = Column(String(20), nullable=False, default=DOC_STATUS_UPLOADED)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="documents")
