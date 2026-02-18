import json
import logging
from typing import Any

from fastapi import APIRouter, Request, Query
from fastapi.responses import PlainTextResponse

from app.config import settings
from app.services.message_handler import process_incoming

logger = logging.getLogger(__name__)

ACTION_FLOW_COMPLETE = "flow_complete"
FLOW_RESPONSE_KEY_SERVICES = "selected_services"

router = APIRouter(prefix="/whatsapp_webhook", tags=["webhook"])


@router.get("", response_class=PlainTextResponse)
def verify_webhook(
    hub_mode: str = Query(alias="hub.mode"),
    hub_verify_token: str = Query(alias="hub.verify_token"),
    hub_challenge: str = Query(alias="hub.challenge"),
):
    """Meta sends GET to verify the webhook URL. Echo hub.challenge if token matches."""
    if hub_mode != "subscribe":
        logger.warning("Webhook GET with hub.mode=%s", hub_mode)
        return PlainTextResponse("Forbidden", status_code=403)
    if hub_verify_token != settings.webhook_verify_token:
        logger.warning("Webhook verify token mismatch")
        return PlainTextResponse("Forbidden", status_code=403)
    return PlainTextResponse(hub_challenge)


def _extract_action_from_message(msg: dict[str, Any]) -> tuple[str, str | None, dict[str, Any] | None]:
    """Extract action string, raw message text, and optional extra context from a message.
    Returns (action, message_text, extra_context). extra_context is None unless action is flow_complete.
    """
    msg_type = msg.get("type") or ""
    message_text: str | None = None
    extra: dict[str, Any] | None = None

    if msg_type == "text":
        text_obj = msg.get("text") or {}
        body = (text_obj.get("body") or "").strip()
        return (body.lower() if body else "general", body or None, None)

    if msg_type == "interactive":
        interactive = msg.get("interactive") or {}
        if interactive.get("type") == "button_reply":
            reply = interactive.get("button_reply") or {}
            action = (reply.get("id") or reply.get("title") or "general").strip().lower()
            message_text = reply.get("title")
            return (action, message_text, None)
        if interactive.get("type") == "list_reply":
            reply = interactive.get("list_reply") or {}
            action = (reply.get("id") or reply.get("title") or "general").strip().lower()
            message_text = reply.get("title")
            return (action, message_text, None)
        if interactive.get("type") == "nfm_reply":
            nfm = interactive.get("nfm_reply") or {}
            response_json_str = nfm.get("response_json") or "{}"
            try:
                data = json.loads(response_json_str)
            except json.JSONDecodeError:
                data = {}
            selected = data.get(FLOW_RESPONSE_KEY_SERVICES)
            if not isinstance(selected, list):
                selected = [selected] if selected is not None else []
            extra = {"flow_selected_services": [str(s) for s in selected if s is not None]}
            return (ACTION_FLOW_COMPLETE, None, extra)

    return ("general", None, None)


@router.post("")
async def whatsapp_webhook_post(request: Request):
    """
    Receive WhatsApp Cloud API webhook events. Always return 200 so Meta does not retry.
    Parse entry/changes/value/messages and extract phone, action; pass to process_incoming.
    """
    try:
        body = await request.json()
    except Exception as e:
        logger.warning("Webhook POST invalid JSON: %s", e)
        return {}

    if body.get("object") != "whatsapp_business_account":
        return {}

    entries = body.get("entry") or []
    for entry in entries:
        changes = entry.get("changes") or []
        for change in changes:
            if change.get("field") != "messages":
                continue
            value = change.get("value") or {}
            metadata = value.get("metadata") or {}
            phone_number_id = metadata.get("phone_number_id", "")
            messages = value.get("messages") or []
            for msg in messages:
                try:
                    from_id = (msg.get("from") or "").strip()
                    if not from_id:
                        continue
                    action, message_text, extra = _extract_action_from_message(msg)
                    
                    # Extract WhatsApp profile name from contacts
                    whatsapp_name = ""
                    contacts = value.get("contacts", [])
                    if contacts:
                        profile = contacts[0].get("profile", {})
                        whatsapp_name = profile.get("name", "")
                    
                    context = {
                        "phone": from_id,
                        "phone_number_id": phone_number_id or settings.whatsapp_phone_id,
                        "action": action,
                        "message_text": message_text,
                        "message_id": msg.get("id"),
                        "timestamp": msg.get("timestamp"),
                        "whatsapp_name": whatsapp_name,
                    }
                    if extra:
                        context.update(extra)
                    process_incoming(context)
                except Exception as e:
                    logger.exception("Error processing message: %s", e)

    return {}
