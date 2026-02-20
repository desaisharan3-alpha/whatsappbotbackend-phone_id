"""
User authentication service
"""
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from passlib.context import CryptContext
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.conversation_message import ConversationMessage
from app.models.service_selection import ServiceSelection
from app.models.customer import Customer

logger = logging.getLogger(__name__)

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT settings
SECRET_KEY = "your-secret-key-change-in-production"  # Move to settings
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash password"""
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def create_user(db: Session, email: str, phone_id: str, name: str, password: str) -> Dict[str, Any]:
    """Create new user"""
    try:
        # Check if user already exists
        existing_user = db.query(User).filter(
            (User.email == email) | (User.phone_id == phone_id)
        ).first()
        
        if existing_user:
            return {
                "success": False,
                "message": "User with this email or phone_id already exists"
            }
        
        # Hash password
        hashed_password = get_password_hash(password)
        
        # Create user
        new_user = User(
            email=email,
            phone_id=phone_id,
            name=name,
            password_hash=hashed_password
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        logger.info(f"✅ Created new user: {email} with phone_id: {phone_id}")
        
        return {
            "success": True,
            "message": "User created successfully",
            "user": {
                "id": str(new_user.id),
                "email": new_user.email,
                "phone_id": new_user.phone_id,
                "name": new_user.name,
                "created_at": new_user.created_at.isoformat()
            }
        }
        
    except Exception as e:
        logger.error(f"❌ Error creating user: {e}")
        db.rollback()
        return {
            "success": False,
            "message": f"Error creating user: {str(e)}"
        }


def authenticate_user(db: Session, email: str, password: str) -> Optional[Dict[str, Any]]:
    """Authenticate user and return user data"""
    try:
        user = db.query(User).filter(User.email == email).first()
        
        if not user:
            logger.warning(f"❌ User not found: {email}")
            return None
        
        if not verify_password(password, user.password_hash):
            logger.warning(f"❌ Invalid password for: {email}")
            return None
        
        if not user.is_active:
            logger.warning(f"❌ Inactive user: {email}")
            return None
        
        logger.info(f"✅ User authenticated: {email}")
        
        return {
            "id": str(user.id),
            "email": user.email,
            "phone_id": user.phone_id,
            "name": user.name,
            "created_at": user.created_at.isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Error authenticating user: {e}")
        return None


def get_user_data_by_phone_id(db: Session, phone_id: str) -> Dict[str, Any]:
    """Get all user data by phone_id"""
    try:
        # Get user info
        user = db.query(User).filter(User.phone_id == phone_id).first()
        if not user:
            return {
                "success": False,
                "message": "User not found"
            }
        
        # Get customer info (linked by phone)
        customer = db.query(Customer).filter(Customer.phone == phone_id).first()
        
        # Get conversation messages
        messages = db.query(ConversationMessage).filter(
            ConversationMessage.phone == phone_id
        ).order_by(ConversationMessage.created_at.desc()).limit(50).all()
        
        # Get service selections
        service_selections = db.query(ServiceSelection).filter(
            ServiceSelection.phone == phone_id
        ).order_by(ServiceSelection.selected_at.desc()).all()
        
        return {
            "success": True,
            "user": {
                "id": str(user.id),
                "email": user.email,
                "phone_id": user.phone_id,
                "name": user.name,
                "created_at": user.created_at.isoformat()
            },
            "customer": {
                "phone": customer.phone,
                "consumer_name": customer.consumer_name,
                "status": customer.status,
                "last_message_at": customer.last_message_at.isoformat() if customer.last_message_at else None
            } if customer else None,
            "messages": [
                {
                    "id": str(msg.id),
                    "message_text": msg.message_text,
                    "sender": msg.sender,
                    "created_at": msg.created_at.isoformat()
                }
                for msg in messages
            ],
            "service_selections": [
                {
                    "id": str(sel.id),
                    "service_name": sel.service_name,
                    "selected_at": sel.selected_at.isoformat()
                }
                for sel in service_selections
            ]
        }
        
    except Exception as e:
        logger.error(f"❌ Error getting user data: {e}")
        return {
            "success": False,
            "message": f"Error getting user data: {str(e)}"
        }
