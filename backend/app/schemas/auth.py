from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str
    remember_me: bool = False


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: Optional[str]
    is_active: bool
    is_verified: bool
    is_admin: bool = False
    created_at: datetime

    class Config:
        from_attributes = True


class AdminUserListItem(BaseModel):
    """User record as returned to admins — no sensitive credential fields"""
    id: int
    email: str
    full_name: Optional[str]
    is_active: bool
    is_verified: bool
    is_admin: bool
    created_at: datetime

    class Config:
        from_attributes = True


class SetAdminRequest(BaseModel):
    is_admin: bool


class SetActiveRequest(BaseModel):
    is_active: bool


class Token(BaseModel):
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[int] = None


class SoapSettingsUpdate(BaseModel):
    """Schema for updating SOAP API settings"""
    wsdl_url: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None  # Plain password, will be encrypted
    client_id: Optional[str] = None


class SoapSettingsResponse(BaseModel):
    """Schema for SOAP settings response (password masked)"""
    wsdl_url: Optional[str] = None
    username: Optional[str] = None
    has_password: bool = False  # Indicates if password is set, but don't return it
    client_id: Optional[str] = None

    class Config:
        from_attributes = True


class ApiKeysUpdate(BaseModel):
    """Schema for saving Inventory API credentials (plain values, encrypted before storage)"""
    subscription_key: Optional[str] = None
    api_key: Optional[str] = None


class ApiKeysResponse(BaseModel):
    """Schema for API key status response — never returns the actual key values"""
    has_subscription_key: bool = False
    has_api_key: bool = False

    class Config:
        from_attributes = True


class UserProfileResponse(BaseModel):
    """Extended user profile with SOAP and Inventory API settings"""
    id: int
    email: str
    full_name: Optional[str]
    is_active: bool
    is_verified: bool
    is_admin: bool = False
    created_at: datetime
    soap_settings: SoapSettingsResponse
    api_key_settings: ApiKeysResponse

    class Config:
        from_attributes = True