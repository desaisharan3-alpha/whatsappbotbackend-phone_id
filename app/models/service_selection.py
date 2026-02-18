import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.enquiry import Base


class ServiceSelection(Base):
    __tablename__ = "service_selections"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    phone: Mapped[str] = mapped_column(
        String(20),
        ForeignKey("conversation_states.phone"),
        nullable=False,
        index=True
    )
    service_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )
    selected_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )

    def __repr__(self):
        return f"<ServiceSelection(id='{self.id}', phone='{self.phone}', service='{self.service_name}')>"
