from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from ..core.database import get_database
from ..core.auth import (
    get_password_hash,
    verify_password,
    create_access_token,
    create_refresh_token,
    get_current_active_user,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    REFRESH_TOKEN_EXPIRE_DAYS
)
from ..models.user import User
from ..schemas.auth import (
    UserCreate, UserLogin, UserResponse, Token,
    SoapSettingsUpdate, SoapSettingsResponse, UserProfileResponse
)
from datetime import timedelta

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def signup(user_data: UserCreate, db: Session = Depends(get_database)):
    """
    Register a new user
    """
    # Check if user already exists
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Create new user
    hashed_password = get_password_hash(user_data.password)
    new_user = User(
        email=user_data.email,
        hashed_password=hashed_password,
        full_name=user_data.full_name
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


@router.post("/login", response_model=Token)
async def login(credentials: UserLogin, db: Session = Depends(get_database)):
    """
    Login with email and password, returns JWT tokens
    """
    # Find user
    user = db.query(User).filter(User.email == credentials.email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Verify password
    if not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user account"
        )

    # Create access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user.id)},
        expires_delta=access_token_expires
    )

    # Create refresh token if "remember me" is enabled
    refresh_token = None
    if credentials.remember_me:
        refresh_token = create_refresh_token(data={"sub": str(user.id)})

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_active_user)):
    """
    Get current logged-in user information
    """
    return current_user


@router.post("/refresh", response_model=Token)
async def refresh_access_token(refresh_token: str, db: Session = Depends(get_database)):
    """
    Refresh access token using refresh token
    """
    from jose import jwt, JWTError
    from ..core.auth import SECRET_KEY, ALGORITHM

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(refresh_token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        token_type: str = payload.get("type")

        if user_id is None or token_type != "refresh":
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    # Verify user exists
    user = db.query(User).filter(User.id == int(user_id)).first()
    if user is None or not user.is_active:
        raise credentials_exception

    # Create new access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user.id)},
        expires_delta=access_token_expires
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,  # Return same refresh token
        "token_type": "bearer"
    }


# Simple encryption helpers for SOAP password (base64 + key XOR for obfuscation)
# In production, use a proper encryption library like cryptography.fernet
import base64

def _encrypt_password(password: str) -> str:
    """Simple obfuscation of password for storage"""
    if not password:
        return ""
    # Simple base64 encoding - in production use proper encryption
    return base64.b64encode(password.encode()).decode()


def _decrypt_password(encrypted: str) -> str:
    """Decrypt stored password"""
    if not encrypted:
        return ""
    try:
        return base64.b64decode(encrypted.encode()).decode()
    except Exception:
        return ""


@router.get("/profile", response_model=UserProfileResponse)
async def get_user_profile(
    current_user: User = Depends(get_current_active_user)
):
    """
    Get current user's full profile including SOAP settings
    """
    soap_settings = SoapSettingsResponse(
        wsdl_url=current_user.soap_wsdl_url,
        username=current_user.soap_username,
        has_password=bool(current_user.soap_password_encrypted),
        client_id=current_user.soap_client_id
    )

    return UserProfileResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        is_active=current_user.is_active,
        is_verified=current_user.is_verified,
        created_at=current_user.created_at,
        soap_settings=soap_settings
    )


@router.get("/soap-settings", response_model=SoapSettingsResponse)
async def get_soap_settings(
    current_user: User = Depends(get_current_active_user)
):
    """
    Get current user's SOAP API settings (password masked)
    """
    return SoapSettingsResponse(
        wsdl_url=current_user.soap_wsdl_url,
        username=current_user.soap_username,
        has_password=bool(current_user.soap_password_encrypted),
        client_id=current_user.soap_client_id
    )


@router.put("/soap-settings", response_model=SoapSettingsResponse)
async def update_soap_settings(
    settings: SoapSettingsUpdate,
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user)
):
    """
    Update current user's SOAP API settings
    """
    # Update only provided fields
    if settings.wsdl_url is not None:
        current_user.soap_wsdl_url = settings.wsdl_url if settings.wsdl_url else None

    if settings.username is not None:
        current_user.soap_username = settings.username if settings.username else None

    if settings.password is not None:
        current_user.soap_password_encrypted = _encrypt_password(settings.password) if settings.password else None

    if settings.client_id is not None:
        current_user.soap_client_id = settings.client_id if settings.client_id else None

    db.commit()
    db.refresh(current_user)

    return SoapSettingsResponse(
        wsdl_url=current_user.soap_wsdl_url,
        username=current_user.soap_username,
        has_password=bool(current_user.soap_password_encrypted),
        client_id=current_user.soap_client_id
    )


@router.get("/soap-settings/credentials")
async def get_soap_credentials(
    current_user: User = Depends(get_current_active_user)
):
    """
    Get SOAP credentials including decrypted password (for internal use).
    This endpoint returns the actual password for use in SOAP calls.
    """
    if not current_user.soap_wsdl_url:
        return {
            "configured": False,
            "credentials": None
        }

    return {
        "configured": True,
        "credentials": {
            "wsdl_url": current_user.soap_wsdl_url,
            "username": current_user.soap_username,
            "password": _decrypt_password(current_user.soap_password_encrypted),
            "client_id": current_user.soap_client_id or ""
        }
    }


@router.delete("/soap-settings")
async def clear_soap_settings(
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user)
):
    """
    Clear all SOAP API settings
    """
    current_user.soap_wsdl_url = None
    current_user.soap_username = None
    current_user.soap_password_encrypted = None
    current_user.soap_client_id = None

    db.commit()

    return {"success": True, "message": "SOAP settings cleared"}
