from sqlalchemy import Column, Integer, String, DateTime, Boolean
from datetime import datetime
from ..core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # SOAP API Settings (stored encrypted/hashed for security)
    soap_wsdl_url = Column(String, nullable=True)
    soap_username = Column(String, nullable=True)
    soap_password_encrypted = Column(String, nullable=True)  # Encrypted password
    soap_client_id = Column(String, nullable=True)

    # Inventory API Keys (Fernet-encrypted, per-user)
    inventory_api_subscription_key_encrypted = Column(String, nullable=True)
    inventory_api_key_encrypted = Column(String, nullable=True)

    def __repr__(self):
        return f"<User(id={self.id}, email={self.email})>"