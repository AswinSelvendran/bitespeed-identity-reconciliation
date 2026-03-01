from sqlalchemy import Column, Integer, String, DateTime, Enum
from datetime import datetime, timezone
import enum
from database import Base

class LinkPrecedence(str, enum.Enum):
    PRIMARY = "primary"
    SECONDARY = "secondary"

class Contact(Base):
    __tablename__ = "contacts"

    id = Column(Integer, primary_key=True, index=True)
    phoneNumber = Column(String, index=True, nullable=True)
    email = Column(String, index=True, nullable=True)
    linkedId = Column(Integer, nullable=True) # ID of another Contact linked to this one
    linkPrecedence = Column(Enum(LinkPrecedence), default=LinkPrecedence.PRIMARY)
    createdAt = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updatedAt = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    deletedAt = Column(DateTime, nullable=True)
