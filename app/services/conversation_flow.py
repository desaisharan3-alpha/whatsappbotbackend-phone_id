"""
CTO flow: Hi -> interactive list (View Services) -> user selects row -> service details + Book Enquiry
-> save enquiry and send confirmation.
"""
import logging

from app.services.conversation_state import (
    STATE_AWAITING_BOOK_ENQUIRY,
    STATE_AWAITING_FLOW_CHOICE,
    STATE_AWAITING_MULTI_BOOK,
    STATE_AWAITING_MULTI_CHOICE,
    STATE_AWAITING_SERVICE_CHOICE,
    clear_state,
    get_state,
    set_seen_list_welcome,
    set_state,
)
from app.config import settings
from app.services.enquiry_service import store_enquiry
from app.services.whatsapp_sender import (
    send_image_message,
    send_interactive_buttons,
    send_interactive_flow,
    send_interactive_list,
    send_text_message,
)

logger = logging.getLogger(__name__)

# MVAD contact (https://www.mvaditsolutions.com/)
CONTACT_LINE = "Visit https://www.mvaditsolutions.com/ or call +91 702223008 | info@mvaditsolutions.com"

# Interactive list payload (View Services) - match curl (with emojis)
LIST_HEADER = "🚀 MVAD IT Solutions"
LIST_BODY = (
    "Hello 👋\n\n"
    "Welcome to MVAD IT Solutions Pvt. Ltd., Pune.\n\n"
    "We build scalable Websites, Mobile Apps & Custom Software for startups and enterprises.\n\n"
    "Explore our services below:"
)
LIST_BODY_SUBSEQUENT = "Tap below to view services."
LIST_FOOTER = "🌐 mvaditsolutions.com | 📞 +91 702223008"
LIST_BUTTON = "View Services"
LIST_SECTIONS = [
    {
        "title": "Website Solutions",
        "rows": [
            {"id": "WEB_BASIC", "title": "Starter Website", "description": "5-page responsive SEO website - From Rs 15,000"},
            {"id": "WEB_PREMIUM", "title": "Premium Website", "description": "Custom UI/UX corporate website - From Rs 25,000"},
        ],
    },
    {
        "title": "Mobile Apps",
        "rows": [
            {"id": "ANDROID_APP", "title": "Android App Dev", "description": "Native Android application - From Rs 50,000"},
            {"id": "IOS_APP", "title": "iOS App Dev", "description": "iPhone & iPad application - From Rs 55,000"},
            {"id": "FULL_APP_PACKAGE", "title": "Full App Package", "description": "Research to launch solution - From Rs 80,000"},
        ],
    },
    {
        "title": "Software Systems",
        "rows": [
            {"id": "CUSTOM_SOFTWARE", "title": "Custom Software", "description": "Business automation systems - From Rs 1,00,000"},
        ],
    },
]

# Row id -> display title (for "Added [title]" and summary)
ROW_ID_TO_TITLE: dict[str, str] = {}
for sec in LIST_SECTIONS:
    for row in sec.get("rows") or []:
        rid = (row.get("id") or "").strip().lower()
        if rid:
            ROW_ID_TO_TITLE[rid] = (row.get("title") or rid).strip()

# Price string per service (used in list description and detail message; description max 72 chars)
SERVICE_PRICES = {
    "web_basic": "From Rs 15,000",
    "web_premium": "From Rs 25,000",
    "android_app": "From Rs 50,000",
    "ios_app": "From Rs 55,000",
    "full_app_package": "From Rs 80,000",
    "custom_software": "From Rs 1,00,000",
}

# Valid list_reply row ids (normalized to lowercase by webhook)
VALID_SERVICE_ACTIONS = {
    "web_basic",
    "web_premium",
    "android_app",
    "ios_app",
    "full_app_package",
    "custom_software",
}

# Service details per row id (with price); shown before Book Enquiry button
SERVICE_DETAILS = {
    "web_basic": "Starter Website: 5-page responsive SEO website. From Rs 15,000. Tap Book Enquiry below to proceed.",
    "web_premium": "Premium Website: Custom UI/UX corporate website. From Rs 25,000. Tap Book Enquiry below to proceed.",
    "android_app": "Android App Dev: Native Android application. From Rs 50,000. Tap Book Enquiry below to proceed.",
    "ios_app": "iOS App Dev: iPhone & iPad application. From Rs 55,000. Tap Book Enquiry below to proceed.",
    "full_app_package": "Full App Package: Research to launch solution. From Rs 80,000. Tap Book Enquiry below to proceed.",
    "custom_software": "Custom Software: Business automation systems. From Rs 1,00,000. Tap Book Enquiry below to proceed.",
}

BOOK_ENQUIRY_BUTTONS = [{"id": "book_enquiry", "title": "Book Enquiry"}]

# Multi-select flow: keyword and Add more / Done
MULTI_KEYWORD_ACTIONS = {"services", "options"}
ADD_MORE_DONE_BUTTONS = [
    {"id": "add_more", "title": "Add another"},
    {"id": "done", "title": "I'm done"},
]
MULTI_ADDED_MSG = "We've added **{title}**. Would you like to add another service, or are you done? Tap a button below."
MULTI_SELECT_ONE = "Please select at least one service to continue."
MULTI_SUMMARY_MSG = "Here's what you selected: {titles}. Please tap **Book Enquiry** below to submit your enquiry."

CONFIRMATION_MESSAGE = (
    "Your enquiry has been successfully booked. Our team will get in touch with you shortly.\n\n"
    + CONTACT_LINE
)

SAY_HI_FALLBACK = "Say Hi to get started.\n\n" + CONTACT_LINE
INVALID_SERVICE_CHOICE = "Please choose one of the options above."
INVALID_BOOK_ENQUIRY = "Please tap Book Enquiry to confirm."

HI_ACTIONS = {"hi", "hello"}

# After Hi: choose one service or multiple services (discovery)
FLOW_CHOICE_BODY = "Would you like to explore one service or add multiple services in a single enquiry? Choose an option below."
FLOW_CHOICE_BUTTONS = [
    {"id": "one_service", "title": "One service"},
    {"id": "multiple_services", "title": "Multiple services"},
]

# WhatsApp Flows: CTA for multi-select flow (checkbox); body for the flow message
FLOW_MULTI_CTA = "Select services"
FLOW_MULTI_BODY = "Tap the button below to select one or more services, then submit."

# Option A: caption for standalone welcome image when user says Hi
WELCOME_IMAGE_CAPTION = "Welcome to MVAD IT Solutions"


def _list_sections_excluding(already_selected: set[str]) -> list[dict]:
    """
    Build list sections with already-selected service ids removed, plus a "Done" section
    with one row "I'm done" so the user can finish from the list.
    """
    sections_out: list[dict] = []
    for sec in LIST_SECTIONS:
        title = sec.get("title") or ""
        rows_in = sec.get("rows") or []
        rows_out = [
            r
            for r in rows_in
            if (r.get("id") or "").strip().lower() not in already_selected
        ]
        if title and rows_out:
            sections_out.append({"title": title, "rows": rows_out})
    sections_out.append({
        "title": "Done",
        "rows": [{"id": "done", "title": "I'm done", "description": ""}],
    })
    return sections_out


def _send_multi_select_message(
    phone_number_id: str, phone: str, list_body: str | None = None
) -> None:
    """Send Flow (checkboxes) if whatsapp_flow_name is set, else interactive list (add-one-by-one)."""
    flow_name = (settings.whatsapp_flow_name or "").strip()
    if flow_name:
        send_interactive_flow(
            phone_number_id,
            phone,
            LIST_HEADER,
            FLOW_MULTI_BODY,
            LIST_FOOTER,
            FLOW_MULTI_CTA,
            flow_name=flow_name,
        )
    else:
        body = list_body or LIST_BODY
        send_interactive_list(
            phone_number_id,
            phone,
            LIST_HEADER,
            body,
            LIST_FOOTER,
            LIST_BUTTON,
            LIST_SECTIONS,
        )


def handle_flow(
    phone: str,
    action: str,
    message_text: str | None,
    phone_number_id: str,
    context: dict | None = None,
) -> bool:
    """
    Run CTO flow. Returns True if the flow handled the message, False to fall back to default message.
    context: optional dict with flow_selected_services (list of ids) when action is flow_complete.
    """
    if not phone_number_id:
        return False

    action_lower = (action or "").strip().lower()
    ctx = context or {}

    # Flow completed (WhatsApp Flows checkbox): store multiple services and confirm
    if action_lower == "flow_complete":
        selected = ctx.get("flow_selected_services") or []
        if isinstance(selected, list) and selected:
            ids = [str(s).strip().lower() for s in selected if s]
            if ids:
                store_enquiry(phone, "multiple", ",".join(ids))
                clear_state(phone)
                send_text_message(phone_number_id, phone, CONFIRMATION_MESSAGE)
                return True
        send_text_message(phone_number_id, phone, MULTI_SELECT_ONE)
        return True

    state_result = get_state(phone)

    # Keyword "services" or "options": start multi-select (Flow with checkboxes if configured, else list)
    if action_lower in MULTI_KEYWORD_ACTIONS:
        set_state(phone, STATE_AWAITING_MULTI_CHOICE, "")
        _send_multi_select_message(phone_number_id, phone)
        return True

    # User says Hi/hello: optional standalone image (Option A) then welcome message + two buttons (with optional image header, Option B)
    if action_lower in HI_ACTIONS:
        set_state(phone, STATE_AWAITING_FLOW_CHOICE, None)
        header_url = (settings.welcome_image_url or "").strip()
        if not header_url and (settings.app_public_url or "").strip():
            base = (settings.app_public_url or "").strip().rstrip("/")
            path = (settings.welcome_image_path or "mvad.png").strip().lstrip("/")
            header_url = f"{base}/static/{path}"
        if not header_url:
            logger.info("Welcome image skipped: WELCOME_IMAGE_URL not set.")
        else:
            logger.info("Sending welcome image and buttons to %s", phone)
            send_image_message(phone_number_id, phone, image_url=header_url, caption=WELCOME_IMAGE_CAPTION)
        send_interactive_buttons(
            phone_number_id,
            phone,
            FLOW_CHOICE_BODY,
            FLOW_CHOICE_BUTTONS,
            header_image_url=header_url or None,
        )
        return True

    # No state and not hi: tell them to say Hi
    if state_result is None:
        send_text_message(phone_number_id, phone, SAY_HI_FALLBACK)
        return True

    if state_result.state == STATE_AWAITING_FLOW_CHOICE:
        if action_lower == "one_service":
            set_state(phone, STATE_AWAITING_SERVICE_CHOICE, None)
            list_body = LIST_BODY_SUBSEQUENT if state_result.has_seen_list_welcome else LIST_BODY
            send_interactive_list(
                phone_number_id,
                phone,
                LIST_HEADER,
                list_body,
                LIST_FOOTER,
                LIST_BUTTON,
                LIST_SECTIONS,
            )
            set_seen_list_welcome(phone)
            return True
        if action_lower == "multiple_services":
            set_state(phone, STATE_AWAITING_MULTI_CHOICE, "")
            list_body = LIST_BODY_SUBSEQUENT if state_result.has_seen_list_welcome else LIST_BODY
            _send_multi_select_message(phone_number_id, phone, list_body=list_body)
            set_seen_list_welcome(phone)
            return True
        send_text_message(phone_number_id, phone, INVALID_SERVICE_CHOICE)
        send_interactive_buttons(phone_number_id, phone, FLOW_CHOICE_BODY, FLOW_CHOICE_BUTTONS)
        return True

    if state_result.state == STATE_AWAITING_SERVICE_CHOICE:
        if action_lower not in VALID_SERVICE_ACTIONS:
            send_text_message(phone_number_id, phone, INVALID_SERVICE_CHOICE)
            return True
        set_state(phone, STATE_AWAITING_BOOK_ENQUIRY, action_lower)
        body = SERVICE_DETAILS.get(action_lower, SERVICE_DETAILS["web_basic"])
        send_interactive_buttons(phone_number_id, phone, body, BOOK_ENQUIRY_BUTTONS)
        return True

    if state_result.state == STATE_AWAITING_BOOK_ENQUIRY:
        if action_lower != "book_enquiry":
            send_text_message(phone_number_id, phone, INVALID_BOOK_ENQUIRY)
            return True
        store_enquiry(phone, state_result.selected_service or "general", "Booked via button")
        clear_state(phone)
        send_text_message(phone_number_id, phone, CONFIRMATION_MESSAGE)
        return True

    if state_result.state == STATE_AWAITING_MULTI_CHOICE:
        if action_lower in VALID_SERVICE_ACTIONS:
            current = (state_result.selected_service or "").strip()
            parts = [p.strip() for p in current.split(",") if p.strip()]
            if action_lower in parts:
                return True
            parts.append(action_lower)
            new_list = ",".join(parts)
            set_state(phone, STATE_AWAITING_MULTI_CHOICE, new_list)
            if state_result.has_seen_list_welcome:
                send_interactive_buttons(
                    phone_number_id,
                    phone,
                    LIST_BODY_SUBSEQUENT,
                    ADD_MORE_DONE_BUTTONS,
                )
            else:
                sections = _list_sections_excluding(set(parts))
                send_interactive_list(
                    phone_number_id,
                    phone,
                    LIST_HEADER,
                    LIST_BODY,
                    LIST_FOOTER,
                    LIST_BUTTON,
                    sections,
                )
            set_seen_list_welcome(phone)
            return True
        if action_lower == "add_more":
            current = (state_result.selected_service or "").strip()
            parts = [p.strip() for p in current.split(",") if p.strip()]
            sections = _list_sections_excluding(set(parts))
            list_body = LIST_BODY_SUBSEQUENT if state_result.has_seen_list_welcome else LIST_BODY
            list_header = "" if state_result.has_seen_list_welcome else LIST_HEADER
            send_interactive_list(
                phone_number_id,
                phone,
                list_header,
                list_body,
                LIST_FOOTER,
                LIST_BUTTON,
                sections,
            )
            set_seen_list_welcome(phone)
            return True
        if action_lower == "done":
            current = (state_result.selected_service or "").strip()
            if not current:
                send_text_message(phone_number_id, phone, MULTI_SELECT_ONE)
                if state_result.has_seen_list_welcome:
                    send_interactive_buttons(
                        phone_number_id,
                        phone,
                        LIST_BODY_SUBSEQUENT,
                        ADD_MORE_DONE_BUTTONS,
                    )
                else:
                    sections = _list_sections_excluding(set())
                    send_interactive_list(
                        phone_number_id,
                        phone,
                        LIST_HEADER,
                        LIST_BODY,
                        LIST_FOOTER,
                        LIST_BUTTON,
                        sections,
                    )
                set_seen_list_welcome(phone)
                return True
            ids = [p.strip() for p in current.split(",") if p.strip()]
            titles = [ROW_ID_TO_TITLE.get(i, i) for i in ids]
            summary = MULTI_SUMMARY_MSG.format(titles=", ".join(titles))
            set_state(phone, STATE_AWAITING_MULTI_BOOK, current)
            send_interactive_buttons(phone_number_id, phone, summary, BOOK_ENQUIRY_BUTTONS)
            return True
        send_text_message(phone_number_id, phone, INVALID_SERVICE_CHOICE)
        return True

    if state_result.state == STATE_AWAITING_MULTI_BOOK:
        if action_lower == "book_enquiry":
            store_enquiry(phone, "multiple", state_result.selected_service or "")
            clear_state(phone)
            send_text_message(phone_number_id, phone, CONFIRMATION_MESSAGE)
            return True
        send_text_message(phone_number_id, phone, INVALID_BOOK_ENQUIRY)
        return True

    # Unknown state: clear and fallback
    clear_state(phone)
    return False
