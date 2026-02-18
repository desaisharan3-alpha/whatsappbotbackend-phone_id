import uuid
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy import String, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.enquiry import Base
#connecting py classess to db tables 


# SQLAlchemy Model (DB)
#------------------------
class Product(Base):
    __tablename__ = "products"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("categories.id"), nullable=False)
    
    # Relationship to Category
    category: Mapped["Category"] = relationship("Category", backref="products")

    def __repr__(self):
        return f"<Product(id='{self.id}', name='{self.name}', category_id='{self.category_id}')>"


# ---------------------------
# Pydantic Models (API)
# ---------------------------
class CategoryResponse(BaseModel):
    id: uuid.UUID
    name: str

    class Config:
        from_attributes = True


class ProductCreate(BaseModel):
    name: str
    description: str
    category_id: uuid.UUID


class ProductResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: str
    category_id: uuid.UUID
    category: Optional[CategoryResponse] = None

    class Config:
        from_attributes = True

#box that holds products and total_count 
class ProductList(BaseModel):
    products: List[ProductResponse]
    total_count: int
