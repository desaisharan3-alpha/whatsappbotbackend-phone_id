"""
Process incoming WhatsApp messages: CTO flow first, then fallback message + optional enquiry store.
"""
import logging

from app.services.contact_service import ensure_contact
from app.services.conversation_flow import handle_flow
from app.services.enquiry_service import store_enquiry
from app.services.whatsapp_sender import send_text_message

logger = logging.getLogger(__name__)

FALLBACK_MESSAGE = "Say Hi to get started."


def process_incoming(context: dict) -> None:
    """
    Run CTO conversational flow; if it does not handle the message, send fallback and optionally store.
    Ensures the sender's phone is in the contacts table (for client to see all customers who have texted).
    """
    phone = context.get("phone", "")
    ensure_contact(phone)
    action = context.get("action", "general")
    message_text = context.get("message_text")
    phone_number_id = context.get("phone_number_id", "")
    message_for_db = (message_text or "") if isinstance(message_text, str) else ""

    if handle_flow(phone, action, message_text, phone_number_id, context=context):
        return

    store_enquiry(phone, action, message_for_db)
    if not phone_number_id:
        logger.warning("No phone_number_id; skipping send to %s", phone)
        return
    send_text_message(phone_number_id, phone, FALLBACK_MESSAGE)
