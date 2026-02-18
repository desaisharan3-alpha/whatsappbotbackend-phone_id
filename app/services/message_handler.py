"""
Process incoming WhatsApp messages: CTO flow first, then fallback message + optional enquiry store.
"""
import logging
from datetime import datetime

from app.services.conversation_flow import handle_flow
from app.services.enquiry_service import store_enquiry
from app.services.whatsapp_sender import send_text_message
from app.models.conversation_state import ConversationState
from app.models.conversation_message import ConversationMessage
from app.models.service_selection import ServiceSelection
from app.models.customer import Customer

logger = logging.getLogger(__name__)

FALLBACK_MESSAGE = "Say Hi to get started."


def process_incoming(context: dict) -> None:
    """
    Run CTO conversational flow; if it does not handle the message, send fallback and optionally store.
    Ensures the sender's phone is in the contacts table (for client to see all customers who have texted).
    """
    logger.info(f" Processing incoming message from context: {context}")
    
    phone = context.get("phone", "")
    message_text = context.get("message_text", "")
    action = context.get("action", "general")
    phone_number_id = context.get("phone_number_id", "")
    message_for_db = (message_text or "") if isinstance(message_text, str) else ""
    
    # Extract WhatsApp profile name from context
    whatsapp_name = context.get("whatsapp_name", "")
    logger.info(f" Extracted data - Phone: {phone}, Message: {message_text}, Action: {action}, PhoneID: {phone_number_id}, WhatsApp Name: {whatsapp_name}")
    
    # Save conversation to database BEFORE flow processing (to capture user messages)
    logger.info(f" Saving conversation to database for {phone}")
    from app.db.session import SessionLocal
    db = SessionLocal()
    try:
        # Check if customer exists first (optimize performance)
        existing_customer = db.query(Customer).filter(Customer.phone == phone).first()
        
        # Only ensure customer if doesn't exist or needs name update
        if not existing_customer or (whatsapp_name and not existing_customer.consumer_name):
            logger.info(f" Ensuring customer record for {phone}")
            _ensure_customer(db, phone, whatsapp_name, message_time)
        else:
            # Just update last message time for existing customer
            existing_customer.last_message_at = message_time
            existing_customer.updated_at = message_time
            logger.info(f"🔄 Updated last message time for existing customer {phone}")
        
        # Store original user message in conversation_messages table
        user_message = message_text if message_text else action
        
        # Use WhatsApp timestamp if available, otherwise current time
        whatsapp_timestamp = context.get("timestamp")
        if whatsapp_timestamp:
            # Convert WhatsApp timestamp to datetime
            message_time = datetime.fromtimestamp(int(whatsapp_timestamp))
        else:
            message_time = datetime.utcnow()
        
        logger.info(f" Message time: {message_time}, User message: '{user_message}'")
        
        # Save to conversation_messages table (full history)
        message_entry = ConversationMessage(
            phone=phone,
            message_text=user_message,
            sender="user",
            created_at=message_time
        )
        db.add(message_entry)
        logger.info(f" Added message entry to conversation_messages table")
        
        # Also update conversation_state table (current flow state)
        conv_state = db.query(ConversationState).filter(ConversationState.phone == phone).first()
        if conv_state:
            # Only update state if it's not a user message
            if not _is_user_message(conv_state.state):
                conv_state.state = action
                conv_state.updated_at = message_time
                logger.info(f" Updated conversation state to: {action}")
                
                # Save service selection if user chose a service
                if _is_service_selection(action, user_message):
                    _save_service_selection(db, phone, action, user_message, message_time)
                    logger.info(f" Saved service selection: {action} for {phone}")
        else:
            # Create new conversation state
            conv_state = ConversationState(
                phone=phone,
                state=action,
                selected_service=None,
                has_seen_list_welcome=False,
                updated_at=message_time
            )
            db.add(conv_state)
            logger.info(f" Created new conversation state: {action}")
            
            # Save service selection for new conversations too
            if _is_service_selection(action, user_message):
                _save_service_selection(db, phone, action, user_message, message_time)
                logger.info(f" Saved service selection: {action} for {phone}")
        
        db.commit()
        logger.info(f" Saved message: '{user_message}' from {phone} at {message_time}")
        print(f" SUCCESS: Saved '{user_message}' from {phone} at {message_time}")
    except Exception as e:
        logger.error(f" Failed to save conversation: {e}")
        print(f" ERROR: Failed to save - {e}")
        db.rollback()
    finally:
        db.close()

    # Process conversation flow AFTER saving user message
    logger.info(f" Processing conversation flow for {phone}")
    if handle_flow(phone, action, message_text, phone_number_id, context=context):
        logger.info(f" Flow handled for {phone}")
        return

    # Store enquiry if not handled by flow
    logger.info(f" Storing enquiry for {phone}")
    store_enquiry(phone, action, message_for_db)
    
    # Send fallback message if needed
    if not phone_number_id:
        logger.warning(f" No phone_number_id; skipping send to {phone}")
        return
    logger.info(f" Sending fallback message to {phone}")
    send_text_message(phone_number_id, phone, FALLBACK_MESSAGE)
    
    logger.info(f" Completed processing message for {phone}")


def _is_user_message(state: str) -> bool:
    """Check if state represents a user message (not a bot state)"""
    user_message_indicators = [
        "hi", "hello", "hey", "help", "services", "products", 
        "web development", "app development", "software development",
        "pricing", "cost", "contact", "info", "details"
    ]
    return state.lower() not in [
        "awaiting_flow_choice",
        "awaiting_service_choice", 
        "awaiting_book_enquiry",
        "awaiting_multi_choice",
        "awaiting_multi_book",
        "awaiting_enquiry_details"
    ] and len(state) > 0


def _ensure_customer(db, phone: str, whatsapp_name: str, message_time: datetime) -> None:
    """Ensure customer record exists for phone number with WhatsApp name"""
    try:
        # Check if customer already exists
        existing_customer = db.query(Customer).filter(Customer.phone == phone).first()
        
        if existing_customer:
            # Update only if name is missing and we have it
            if whatsapp_name and not existing_customer.consumer_name:
                existing_customer.consumer_name = whatsapp_name
                existing_customer.last_message_at = message_time
                existing_customer.updated_at = message_time
                logger.info(f"🔄 Updated customer name to '{whatsapp_name}' for {phone}")
            else:
                # Just update last message time
                existing_customer.last_message_at = message_time
                existing_customer.updated_at = message_time
                logger.info(f"🔄 Updated last message time for existing customer {phone}")
        else:
            # Create new customer only if doesn't exist
            new_customer = Customer(
                phone=phone,
                consumer_name=whatsapp_name,
                first_name=None,
                last_name=None,
                email=None,
                company=None,
                status="active",
                last_message_at=message_time
            )
            db.add(new_customer)
            logger.info(f"🆕 Created new customer record for {phone} with name '{whatsapp_name}'")
        
        db.commit()
    except Exception as e:
        logger.error(f"❌ Failed to ensure customer: {e}")
        db.rollback()


def _is_service_selection(action: str, user_message: str) -> bool:
    """Check if user selected a service"""
    service_keywords = [
        "web development", "app development", "software development",
        "website design", "mobile app", "custom software",
        "basic website", "premium website", "ecommerce",
        "seo services", "digital marketing", "hosting"
    ]
    
    # Check if action or message contains service keywords
    action_lower = action.lower()
    message_lower = user_message.lower() if user_message else ""
    
    for service in service_keywords:
        if service in action_lower or service in message_lower:
            return True
    
    return False


def _save_service_selection(db, phone: str, service: str, user_message: str, message_time: datetime) -> None:
    """Save service selection to service_selections table"""
    try:
        # Check if service already exists for this phone
        from app.models.service_selection import ServiceSelection
        existing_selection = db.query(ServiceSelection).filter(
            ServiceSelection.phone == phone
        ).order_by(ServiceSelection.selected_at.desc()).first()
        
        if existing_selection:
            # Update existing selection
            existing_selection.service_name = service
            existing_selection.selected_at = message_time
            logger.info(f"🔄 Updated service selection: {service}")
        else:
            # Create new service selection
            service_selection = ServiceSelection(
                phone=phone,
                service_name=service,
                selected_at=message_time
            )
            db.add(service_selection)
            logger.info(f"🆕 Created service selection: {service}")
        
        db.commit()
    except Exception as e:
        logger.error(f"❌ Failed to save service selection: {e}")
        db.rollback()
