"""
User Authentication API Routes
"""
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.auth_service import (
    create_user, 
    authenticate_user, 
    create_access_token,
    get_user_data_by_phone_id
)

router = APIRouter(prefix="/auth", tags=["authentication"])

# OAuth2 scheme for token authentication
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")


# Pydantic Models
class UserCreate(BaseModel):
    email: EmailStr
    phone_id: str
    name: str
    password: str


class UserResponse(BaseModel):
    success: bool
    message: str
    user: dict = None


class Token(BaseModel):
    access_token: str
    token_type: str
    user: dict


class UserDataResponse(BaseModel):
    success: bool
    message: str
    user: dict = None
    customer: dict = None
    messages: list = None
    service_selections: list = None


# Helper function to get current user from token
async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        from jose import jwt, JWTError
        from app.services.auth_service import SECRET_KEY, ALGORITHM
        
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user_data = authenticate_user(db, email, "")  # We'll need to modify this
    if user_data is None:
        raise credentials_exception
    
    return user_data


@router.post("/register", response_model=UserResponse)
async def register_user(user_data: UserCreate, db: Session = Depends(get_db)):
    """Register a new user"""
    result = create_user(
        db=db,
        email=user_data.email,
        phone_id=user_data.phone_id,
        name=user_data.name,
        password=user_data.password
    )
    
    if result["success"]:
        return UserResponse(
            success=True,
            message=result["message"],
            user=result["user"]
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["message"]
        )


@router.post("/token", response_model=Token)
async def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """Login and get access token"""
    user_data = authenticate_user(db, form_data.username, form_data.password)
    
    if not user_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=30)
    access_token = create_access_token(
        data={"sub": user_data["email"]}, 
        expires_delta=access_token_expires
    )
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=user_data
    )


@router.get("/user-data/{phone_id}", response_model=UserDataResponse)
async def get_user_data(
    phone_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get user data by phone_id (authenticated users only)"""
    
    # Verify user can only access their own data
    if current_user["phone_id"] != phone_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You can only access your own data"
        )
    
    result = get_user_data_by_phone_id(db, phone_id)
    
    if result["success"]:
        return UserDataResponse(
            success=True,
            message="User data retrieved successfully",
            user=result["user"],
            customer=result["customer"],
            messages=result["messages"],
            service_selections=result["service_selections"]
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=result["message"]
        )


@router.get("/me", response_model=dict)
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """Get current authenticated user info"""
    return {
        "success": True,
        "user": current_user
    }
