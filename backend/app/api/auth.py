from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from ..core.database import get_database
from ..core.auth import (
    get_password_hash,
    verify_password,
    create_access_token,
    create_refresh_token,
    get_current_active_user,
    get_current_admin_user,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    REFRESH_TOKEN_EXPIRE_DAYS
)
from ..models.user import User
from ..schemas.auth import (
    UserCreate, UserLogin, UserResponse, Token,
    SoapSettingsUpdate, SoapSettingsResponse, UserProfileResponse,
    ApiKeysUpdate, ApiKeysResponse,
    AdminUserListItem, SetAdminRequest, SetActiveRequest,
)
from ..core.encryption import encrypt, decrypt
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


import base64


def _compat_decrypt(value: str) -> str:
    """
    Decrypt a stored SOAP credential value.
    Tries Fernet first (new format), then base64 (legacy password format),
    then returns the value as-is (legacy plaintext username).
    This ensures existing stored data keeps working after the upgrade.
    """
    if not value:
        return ""
    # Try Fernet (new format)
    result = decrypt(value)
    if result:
        return result
    # Try base64 (legacy password storage)
    try:
        return base64.b64decode(value.encode()).decode()
    except Exception:
        pass
    # Return as plaintext (legacy unencrypted username)
    return value


@router.get("/profile", response_model=UserProfileResponse)
async def get_user_profile(
    current_user: User = Depends(get_current_active_user)
):
    """
    Get current user's full profile including SOAP settings
    """
    soap_settings = SoapSettingsResponse(
        wsdl_url=current_user.soap_wsdl_url,
        username=_compat_decrypt(current_user.soap_username) if current_user.soap_username else None,
        has_password=bool(current_user.soap_password_encrypted),
        client_id=current_user.soap_client_id
    )

    api_key_settings = ApiKeysResponse(
        has_subscription_key=bool(current_user.inventory_api_subscription_key_encrypted),
        has_api_key=bool(current_user.inventory_api_key_encrypted),
    )

    return UserProfileResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        is_active=current_user.is_active,
        is_verified=current_user.is_verified,
        created_at=current_user.created_at,
        soap_settings=soap_settings,
        api_key_settings=api_key_settings,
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
        username=_compat_decrypt(current_user.soap_username) if current_user.soap_username else None,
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
        current_user.soap_username = encrypt(settings.username) if settings.username else None

    if settings.password is not None:
        current_user.soap_password_encrypted = encrypt(settings.password) if settings.password else None

    if settings.client_id is not None:
        current_user.soap_client_id = settings.client_id if settings.client_id else None

    db.commit()
    db.refresh(current_user)

    return SoapSettingsResponse(
        wsdl_url=current_user.soap_wsdl_url,
        username=_compat_decrypt(current_user.soap_username) if current_user.soap_username else None,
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
            "username": _compat_decrypt(current_user.soap_username) if current_user.soap_username else "",
            "password": _compat_decrypt(current_user.soap_password_encrypted) if current_user.soap_password_encrypted else "",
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


# ─── Inventory API Key endpoints ──────────────────────────────────────────────

@router.get("/api-keys", response_model=ApiKeysResponse)
async def get_api_keys(current_user: User = Depends(get_current_active_user)):
    """
    Return whether Inventory API keys are configured for the current user.
    The actual key values are never returned.
    """
    return ApiKeysResponse(
        has_subscription_key=bool(current_user.inventory_api_subscription_key_encrypted),
        has_api_key=bool(current_user.inventory_api_key_encrypted),
    )


@router.put("/api-keys", response_model=ApiKeysResponse)
async def save_api_keys(
    keys: ApiKeysUpdate,
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user),
):
    """
    Save Inventory API keys for the current user.
    Values are encrypted with Fernet before being written to the database.
    Pass only the fields you want to update; omit fields to keep existing values.
    """
    if keys.subscription_key is not None:
        current_user.inventory_api_subscription_key_encrypted = (
            encrypt(keys.subscription_key) if keys.subscription_key else None
        )
    if keys.api_key is not None:
        current_user.inventory_api_key_encrypted = (
            encrypt(keys.api_key) if keys.api_key else None
        )

    db.commit()
    db.refresh(current_user)

    return ApiKeysResponse(
        has_subscription_key=bool(current_user.inventory_api_subscription_key_encrypted),
        has_api_key=bool(current_user.inventory_api_key_encrypted),
    )


@router.delete("/api-keys")
async def clear_api_keys(
    db: Session = Depends(get_database),
    current_user: User = Depends(get_current_active_user),
):
    """Clear stored Inventory API keys for the current user."""
    current_user.inventory_api_subscription_key_encrypted = None
    current_user.inventory_api_key_encrypted = None
    db.commit()
    return {"success": True, "message": "Inventory API keys cleared"}


@router.post("/api-keys/test")
async def test_api_connection(
    keys: ApiKeysUpdate,
    current_user: User = Depends(get_current_active_user),
):
    """
    Test the Retail Express RESTful API connection.
    Supply keys in the request body to test before saving, or leave them blank
    to test using the keys already stored for this user.
    """
    from ..services import inventory_api_service
    import requests as req_lib

    # Resolve which keys to use: form values take priority over stored keys
    sub_key = keys.subscription_key
    api_key = keys.api_key

    if not sub_key:
        sub_key = decrypt(current_user.inventory_api_subscription_key_encrypted) \
            if current_user.inventory_api_subscription_key_encrypted else ""
    if not api_key:
        api_key = decrypt(current_user.inventory_api_key_encrypted) \
            if current_user.inventory_api_key_encrypted else ""

    if not sub_key or not api_key:
        raise HTTPException(
            status_code=400,
            detail="Both Subscription Key and API Key are required to test the connection."
        )

    try:
        data = inventory_api_service.fetch_page(sub_key, api_key, page_number=1, page_size=1)
        items = inventory_api_service._extract_items(data)
        total = inventory_api_service._get_total(data)
        count_msg = f"{total:,} products found" if total else f"{len(items)} item(s) returned"
        return {"success": True, "message": f"Connection successful! {count_msg}."}
    except req_lib.exceptions.HTTPError as exc:
        status_code = exc.response.status_code if exc.response is not None else 502
        raise HTTPException(
            status_code=502,
            detail=f"API returned HTTP {status_code}. Check your keys and try again."
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Connection failed: {str(exc)}")


# ─── Admin endpoints ───────────────────────────────────────────────────────────

@router.get("/admin/users", response_model=list[AdminUserListItem])
async def list_all_users(
    db: Session = Depends(get_database),
    _: User = Depends(get_current_admin_user),
):
    """Return all registered users. Admin only."""
    return db.query(User).order_by(User.created_at).all()


@router.put("/admin/users/{user_id}/set-admin", response_model=AdminUserListItem)
async def set_user_admin(
    user_id: int,
    body: SetAdminRequest,
    db: Session = Depends(get_database),
    current_admin: User = Depends(get_current_admin_user),
):
    """Grant or revoke admin privileges for a user. Admin only."""
    if user_id == current_admin.id and not body.is_admin:
        raise HTTPException(status_code=400, detail="You cannot remove your own admin privileges.")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    user.is_admin = body.is_admin
    db.commit()
    db.refresh(user)
    return user


@router.put("/admin/users/{user_id}/set-active", response_model=AdminUserListItem)
async def set_user_active(
    user_id: int,
    body: SetActiveRequest,
    db: Session = Depends(get_database),
    current_admin: User = Depends(get_current_admin_user),
):
    """Activate or deactivate a user account. Admin only."""
    if user_id == current_admin.id and not body.is_active:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own account.")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    user.is_active = body.is_active
    db.commit()
    db.refresh(user)
    return user
