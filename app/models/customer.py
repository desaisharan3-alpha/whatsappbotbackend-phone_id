import uuid
from datetime import datetime
from sqlalchemy import String, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.enquiry import Base


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    phone: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        nullable=False,
        index=True
    )
    consumer_name: Mapped[str] = mapped_column(
        String(100),
        nullable=True
    )
    first_name: Mapped[str] = mapped_column(
        String(100),
        nullable=True
    )
    last_name: Mapped[str] = mapped_column(
        String(100),
        nullable=True
    )
    email: Mapped[str] = mapped_column(
        String(255),
        nullable=True
    )
    company: Mapped[str] = mapped_column(
        String(200),
        nullable=True
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default="active"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )
    last_message_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=True
    )

    def __repr__(self):
        return f"<Customer(id='{self.id}', phone='{self.phone}', consumer_name='{self.consumer_name}')>"
