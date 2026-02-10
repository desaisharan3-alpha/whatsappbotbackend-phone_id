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


def send_image_message(
    phone_number_id: str,
    to: str,
    image_url: str | None = None,
    image_id: str | None = None,
    caption: str | None = None,
) -> bool:
    """
    Send an image via WhatsApp Cloud API. Provide image_url (HTTPS) or image_id (Meta media id).
    caption optional; max 1024 chars. Returns True if sent, False on error. Never raises.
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

    if not image_url and not image_id:
        logger.warning("send_image_message: image_url or image_id required")
        return False

    image_obj: dict = {"link": image_url} if image_url else {"id": image_id}
    if caption:
        image_obj = {**image_obj, "caption": (caption or "")[:1024]}
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": recipient,
        "type": "image",
        "image": image_obj,
    }

    url = f"{API_BASE}/{pid}/messages"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    try:
        with httpx.Client(timeout=TIMEOUT) as client:
            resp = client.post(url, json=payload, headers=headers)
        if resp.status_code >= 400:
            logger.warning("WhatsApp API error: status=%s body=%s", resp.status_code, resp.text[:200])
            return False
        logger.debug("Image message sent to %s", recipient)
        return True
    except Exception as e:
        logger.exception("WhatsApp send failed: %s", e)
        return False


def send_interactive_buttons(
    phone_number_id: str,
    to: str,
    body_text: str,
    buttons: list[dict[str, str]],
    header_image_url: str | None = None,
    header_image_id: str | None = None,
) -> bool:
    """
    Send an interactive message with reply buttons (max 3). Each button: {"id": str, "title": str}; title max 20 chars.
    header_image_url or header_image_id: optional image as header (button-type interactive supports image header).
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

    interactive: dict = {
        "type": "button",
        "body": {"text": (body_text or "")[:1024]},
        "action": {"buttons": action_buttons},
    }
    if header_image_url or header_image_id:
        interactive["header"] = {
            "type": "image",
            "image": {"link": header_image_url} if header_image_url else {"id": header_image_id},
        }

    url = f"{API_BASE}/{pid}/messages"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": recipient,
        "type": "interactive",
        "interactive": interactive,
    }

    try:
        with httpx.Client(timeout=TIMEOUT) as client:
            resp = client.post(url, json=payload, headers=headers)
        if resp.status_code >= 400:
            logger.warning("WhatsApp API error: status=%s body=%s", resp.status_code, resp.text[:200])
            return False
        if header_image_url or header_image_id:
            logger.debug("Interactive with image header sent to %s", recipient)
        return True
    except Exception as e:
        logger.exception("WhatsApp send failed: %s", e)
        return False


def send_interactive_list(
    phone_number_id: str,
    to: str,
    header_text: str | None,
    body_text: str,
    footer_text: str | None,
    button_text: str,
    sections: list[dict],
) -> bool:
    """
    Send an interactive list message (one button that opens sections/rows).
    header_text/footer_text optional; body_text required; button_text max 20 chars.
    sections: list of {"title": str, "rows": [{"id": str, "title": str, "description": str}]}.
    API limits: header 60, footer 60, section title 24, row id 200, row title 24, row description 72.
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

    if not body_text or not sections:
        logger.warning("Interactive list: body and sections required")
        return False

    button = (button_text or "")[:20]
    if not button:
        logger.warning("Interactive list: button text required")
        return False

    action_sections = []
    for sec in sections[:10]:
        title = (sec.get("title") or "")[:24]
        rows_in = sec.get("rows") or []
        rows_out = []
        for r in rows_in:
            rid = (r.get("id") or "")[:200]
            rtitle = (r.get("title") or "")[:24]
            rdesc = (r.get("description") or "")[:72]
            if not rid or not rtitle:
                continue
            rows_out.append({"id": rid, "title": rtitle, "description": rdesc})
        if title and rows_out:
            action_sections.append({"title": title, "rows": rows_out})

    if not action_sections:
        logger.warning("Interactive list: no valid sections")
        return False

    interactive: dict = {
        "type": "list",
        "body": {"text": (body_text or "")[:1024]},
        "action": {"button": button, "sections": action_sections},
    }
    if header_text:
        interactive["header"] = {"type": "text", "text": (header_text or "")[:60]}
    if footer_text:
        interactive["footer"] = {"text": (footer_text or "")[:60]}

    url = f"{API_BASE}/{pid}/messages"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": recipient,
        "type": "interactive",
        "interactive": interactive,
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


def send_interactive_flow(
    phone_number_id: str,
    to: str,
    header_text: str | None,
    body_text: str,
    footer_text: str | None,
    flow_cta: str,
    flow_name: str | None = None,
    flow_id: str | None = None,
) -> bool:
    """
    Send an interactive Flow message (user taps CTA to open Flow screen).
    flow_name or flow_id must be set (Flow must be published in Meta).
    flow_cta: button text (e.g. "Select services"), max 30 chars.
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

    if not body_text:
        logger.warning("Interactive flow: body required")
        return False

    if not flow_name and not flow_id:
        logger.warning("Interactive flow: flow_name or flow_id required")
        return False

    cta = (flow_cta or "Open")[:30]
    params: dict = {
        "flow_message_version": "3",
        "flow_cta": cta,
    }
    if flow_id:
        params["flow_id"] = flow_id
    else:
        params["flow_name"] = flow_name

    interactive = {
        "type": "flow",
        "body": {"text": (body_text or "")[:1024]},
        "action": {"name": "flow", "parameters": params},
    }
    if header_text:
        interactive["header"] = {"type": "text", "text": (header_text or "")[:60]}
    if footer_text:
        interactive["footer"] = {"text": (footer_text or "")[:60]}

    url = f"{API_BASE}/{pid}/messages"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": recipient,
        "type": "interactive",
        "interactive": interactive,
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
