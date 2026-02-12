from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.models.enquiry import Base

engine = (
    create_engine(
        settings.database_url,
        pool_pre_ping=True,
        connect_args={"sslmode": "require"},
    )
    if settings.database_url
    else None
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine) if engine else None


def get_db():
    if SessionLocal is None:
        return
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
