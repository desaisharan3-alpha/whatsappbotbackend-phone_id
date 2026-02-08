"""
Store incoming enquiries in PostgreSQL. On DB failure we log and continue (degraded mode).
"""
import logging

from app.db.session import SessionLocal
from app.models.enquiry import Enquiry

logger = logging.getLogger(__name__)


def store_enquiry(phone: str, service: str, message: str) -> bool:
    """
    Persist one enquiry. Returns True if stored, False on error.
    Uses parameterized inserts only. Never raises. No-op if DB not configured.
    """
    if SessionLocal is None:
        return False
    if not phone or not isinstance(phone, str):
        phone = ""
    if not service or not isinstance(service, str):
        service = "general"
    message = (message or "") if isinstance(message, str) else ""

    try:
        db = SessionLocal()
        try:
            row = Enquiry(phone=phone, service=service, message=message)
            db.add(row)
            db.commit()
            return True
        finally:
            db.close()
    except Exception as e:
        logger.exception("Failed to store enquiry: %s", e)
        return False
