from datetime import datetime

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.enquiry import Base


class ConversationState(Base):
    __tablename__ = "conversation_states"

    phone: Mapped[str] = mapped_column(String(32), primary_key=True)
    state: Mapped[str] = mapped_column(String(64), nullable=False)
    selected_service: Mapped[str | None] = mapped_column(String(256), nullable=True)
    has_seen_list_welcome: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
