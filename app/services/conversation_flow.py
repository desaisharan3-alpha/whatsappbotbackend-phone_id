"""
CTO flow: Hi -> intro with 3 buttons (Mobile Application, Website, Custom Software)
-> service details + Book Enquiry button -> save enquiry and send confirmation.
"""
import logging

from app.services.conversation_state import (
    STATE_AWAITING_BOOK_ENQUIRY,
    STATE_AWAITING_SERVICE_CHOICE,
    clear_state,
    get_state,
    set_state,
)
from app.services.enquiry_service import store_enquiry
from app.services.whatsapp_sender import send_interactive_buttons, send_text_message

logger = logging.getLogger(__name__)

# MVAD contact (https://www.mvaditsolutions.com/)
CONTACT_LINE = "Visit https://www.mvaditsolutions.com/ or call +91 702223008 | info@mvaditsolutions.com"

INTRO_BODY = (
    "Hi Sir, we provide complete digital solutions including Mobile Application Development, "
    "Website Development, and Custom Software Development tailored to your business needs.\n\n"
    + CONTACT_LINE
)

INTRO_BUTTONS = [
    {"id": "mobile_application", "title": "Mobile Application"},
    {"id": "website", "title": "Website"},
    {"id": "custom_software", "title": "Custom Software"},
]

# Placeholder service details (replace when templates finalize)
SERVICE_DETAILS = {
    "mobile_application": (
        "Mobile Application: We build Android and iOS apps tailored to your business. "
        "Tap Book Enquiry below to proceed."
    ),
    "website": (
        "Website: We create professional and scalable websites. "
        "Tap Book Enquiry below to proceed."
    ),
    "custom_software": (
        "Custom Software: We deliver tailored software for your workflow. "
        "Tap Book Enquiry below to proceed."
    ),
}

BOOK_ENQUIRY_BUTTONS = [{"id": "book_enquiry", "title": "Book Enquiry"}]

CONFIRMATION_MESSAGE = (
    "Your enquiry has been successfully booked. Our team will get in touch with you shortly.\n\n"
    + CONTACT_LINE
)

SAY_HI_FALLBACK = "Say Hi to get started.\n\n" + CONTACT_LINE
INVALID_SERVICE_CHOICE = "Please choose one of the options above."
INVALID_BOOK_ENQUIRY = "Please tap Book Enquiry to confirm."

HI_ACTIONS = {"hi", "hello"}

VALID_SERVICE_ACTIONS = {"mobile_application", "website", "custom_software"}


def handle_flow(phone: str, action: str, message_text: str | None, phone_number_id: str) -> bool:
    """
    Run CTO flow. Returns True if the flow handled the message, False to fall back to default message.
    """
    if not phone_number_id:
        return False

    state_result = get_state(phone)
    action_lower = (action or "").strip().lower()

    # User says Hi/hello: send intro with 3 buttons, set awaiting_service_choice
    if action_lower in HI_ACTIONS:
        set_state(phone, STATE_AWAITING_SERVICE_CHOICE, None)
        send_interactive_buttons(phone_number_id, phone, INTRO_BODY, INTRO_BUTTONS)
        return True

    # No state and not hi: tell them to say Hi
    if state_result is None:
        send_text_message(phone_number_id, phone, SAY_HI_FALLBACK)
        return True

    if state_result.state == STATE_AWAITING_SERVICE_CHOICE:
        if action_lower not in VALID_SERVICE_ACTIONS:
            send_text_message(phone_number_id, phone, INVALID_SERVICE_CHOICE)
            return True
        set_state(phone, STATE_AWAITING_BOOK_ENQUIRY, action_lower)
        body = SERVICE_DETAILS.get(action_lower, SERVICE_DETAILS["website"])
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

    # Unknown state: clear and fallback
    clear_state(phone)
    return False
