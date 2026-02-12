"""
Per-user conversation state for the CTO flow. Stored in DB; no state = new session.
"""
import logging
from dataclasses import dataclass

from app.db.session import SessionLocal
from app.models.conversation_state import ConversationState

logger = logging.getLogger(__name__)

STATE_AWAITING_FLOW_CHOICE = "awaiting_flow_choice"
STATE_AWAITING_SERVICE_CHOICE = "awaiting_service_choice"
STATE_AWAITING_BOOK_ENQUIRY = "awaiting_book_enquiry"
STATE_AWAITING_MULTI_CHOICE = "awaiting_multi_choice"
STATE_AWAITING_MULTI_BOOK = "awaiting_multi_book"
STATE_AWAITING_ENQUIRY_DETAILS = "awaiting_enquiry_details"


@dataclass
class StateResult:
    state: str
    selected_service: str | None
    has_seen_list_welcome: bool = False


def get_state(phone: str) -> StateResult | None:
    """Return current state for phone, or None if no state (new session)."""
    if not phone or SessionLocal is None:
        return None
    try:
        db = SessionLocal()
        try:
            row = db.query(ConversationState).filter(ConversationState.phone == phone).first()
            if row is None:
                return None
            return StateResult(
                state=row.state,
                selected_service=row.selected_service,
                has_seen_list_welcome=getattr(row, "has_seen_list_welcome", False),
            )
        finally:
            db.close()
    except Exception as e:
        logger.exception("get_state failed: %s", e)
        return None


def set_state(phone: str, state: str, selected_service: str | None = None) -> bool:
    """Upsert state for phone. Returns True on success."""
    if not phone or SessionLocal is None:
        return False
    try:
        db = SessionLocal()
        try:
            row = db.query(ConversationState).filter(ConversationState.phone == phone).first()
            if row:
                row.state = state
                row.selected_service = selected_service
            else:
                db.add(ConversationState(phone=phone, state=state, selected_service=selected_service, has_seen_list_welcome=False))
            db.commit()
            return True
        finally:
            db.close()
    except Exception as e:
        logger.exception("set_state failed: %s", e)
        return False


def set_seen_list_welcome(phone: str) -> bool:
    """Set has_seen_list_welcome to True for this phone. No-op if no row exists."""
    if not phone or SessionLocal is None:
        return False
    try:
        db = SessionLocal()
        try:
            row = db.query(ConversationState).filter(ConversationState.phone == phone).first()
            if row:
                row.has_seen_list_welcome = True
                db.commit()
            return True
        finally:
            db.close()
    except Exception as e:
        logger.exception("set_seen_list_welcome failed: %s", e)
        return False


def clear_state(phone: str) -> bool:
    """Remove state for phone (e.g. after enquiry completed). Returns True on success."""
    if not phone or SessionLocal is None:
        return False
    try:
        db = SessionLocal()
        try:
            db.query(ConversationState).filter(ConversationState.phone == phone).delete()
            db.commit()
            return True
        finally:
            db.close()
    except Exception as e:
        logger.exception("clear_state failed: %s", e)
        return False
