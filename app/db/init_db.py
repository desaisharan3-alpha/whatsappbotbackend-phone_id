from app.db.session import engine
from app.models.contact import Contact
from app.models.conversation_state import ConversationState
from app.models.enquiry import Base


def init_db() -> None:
    """Create all tables. Safe to call if they already exist. No-op if engine is None."""
    if engine is not None:
        Base.metadata.create_all(bind=engine)
