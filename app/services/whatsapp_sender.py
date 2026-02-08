"""
Send text messages via WhatsApp Cloud API. Token from config; errors logged, never raised.
"""
import logging

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

API_BASE = "https://graph.facebook.com/v18.0"
TIMEOUT = 15.0


def _normalize_phone(to: str) -> str:
    """Strip + and spaces for API."""
    return (to or "").strip().lstrip("+").replace(" ", "")


def send_text_message(phone_number_id: str, to: str, body: str) -> bool:
    """
    Send a text message via WhatsApp Cloud API.
    Returns True if sent, False on error. Never raises; token never logged.
    """
    token = settings.whatsapp_token
    if not token:
        logger.warning("WhatsApp token not set; skipping send")
        return False

    pid = (phone_number_id or settings.whatsapp_phone_id or "").strip()
    if not pid:
        logger.warning("No phone_number_id; skipping send")
        return False

    recipient = _normalize_phone(to)
    if not recipient:
        logger.warning("Empty recipient; skipping send")
        return False

    url = f"{API_BASE}/{pid}/messages"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": recipient,
        "type": "text",
        "text": {"body": (body or "")[:4096]},
    }

    try:
        with httpx.Client(timeout=TIMEOUT) as client:
            resp = client.post(url, json=payload, headers=headers)
        if resp.status_code >= 400:
            logger.warning("WhatsApp API error: status=%s body=%s", resp.status_code, resp.text[:200])
            return False
        return True
    except Exception as e:
        logger.exception("WhatsApp send failed: %s", e)
        return False


def send_interactive_buttons(
    phone_number_id: str,
    to: str,
    body_text: str,
    buttons: list[dict[str, str]],
) -> bool:
    """
    Send an interactive message with reply buttons (max 3). Each button: {"id": str, "title": str}; title max 20 chars.
    Returns True if sent, False on error. Never raises.
    """
    token = settings.whatsapp_token
    if not token:
        logger.warning("WhatsApp token not set; skipping send")
        return False

    pid = (phone_number_id or settings.whatsapp_phone_id or "").strip()
    if not pid:
        logger.warning("No phone_number_id; skipping send")
        return False

    recipient = _normalize_phone(to)
    if not recipient:
        logger.warning("Empty recipient; skipping send")
        return False

    if not buttons or len(buttons) > 3:
        logger.warning("Interactive buttons: need 1-3 buttons")
        return False

    action_buttons = []
    for b in buttons:
        bid = (b.get("id") or "").strip()
        title = (b.get("title") or "")[:20]
        if not bid or not title:
            continue
        action_buttons.append({"type": "reply", "reply": {"id": bid, "title": title}})

    if not action_buttons:
        logger.warning("Interactive buttons: no valid button")
        return False

    url = f"{API_BASE}/{pid}/messages"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": recipient,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {"text": (body_text or "")[:1024]},
            "action": {"buttons": action_buttons},
        },
    }

    try:
        with httpx.Client(timeout=TIMEOUT) as client:
            resp = client.post(url, json=payload, headers=headers)
        if resp.status_code >= 400:
            logger.warning("WhatsApp API error: status=%s body=%s", resp.status_code, resp.text[:200])
            return False
        return True
    except Exception as e:
        logger.exception("WhatsApp send failed: %s", e)
        return False
