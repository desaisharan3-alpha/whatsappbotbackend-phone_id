"""
Ensure a contact (phone number) exists in the contacts table. Used when a message is received.
On DB failure we log and return False; message processing continues.
"""
import logging

from sqlalchemy.exc import OperationalError

from app.db.session import SessionLocal
from app.models.contact import Contact

logger = logging.getLogger(__name__)


def ensure_contact(phone: str) -> bool:
    """
    If the phone number exists in contacts, return True. If not, insert it and return True.
    Returns False only when DB is unavailable or an error occurs. Never raises.
    """
    if SessionLocal is None:
        return False
    phone = (phone or "").strip() if isinstance(phone, str) else ""
    if not phone:
        return False
    try:
        db = SessionLocal()
        try:
            existing = db.query(Contact).filter(Contact.phone == phone).first()
            if existing:
                return True
            db.add(Contact(phone=phone))
            db.commit()
            return True
        finally:
            db.close()
    except OperationalError as e:
        logger.warning("Database unavailable for ensure_contact: %s", e)
        return False
    except Exception as e:
        logger.exception("Failed to ensure contact: %s", e)
        return False
