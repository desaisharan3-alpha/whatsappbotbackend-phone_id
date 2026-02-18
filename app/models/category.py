import uuid
from sqlalchemy import String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.enquiry import Base #python modules to database connect

#define the table categories in db 
class Category(Base):
    __tablename__ = "categories"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4 # auto create new uuid 
    )
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)# two category have no same name 

    def __repr__(self):
        return f"<Category(id='{self.id}', name='{self.name}')>"
#helper function to useful for printing category object 