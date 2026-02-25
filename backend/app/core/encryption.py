"""
Fernet symmetric encryption helpers for sensitive credentials stored in the DB.

The encryption key is derived deterministically from the app SECRET_KEY using
PBKDF2-SHA256, so no extra env var is needed. Changing SECRET_KEY will make
existing encrypted values unreadable (treat it like a key rotation).
"""
import base64
import logging
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

logger = logging.getLogger(__name__)

# Fixed salt — security comes from the SECRET_KEY, not the salt
_SALT = b"inv_api_keys_fernet_v1"
_fernet_instance: Fernet | None = None


def _get_fernet() -> Fernet:
    """Return a cached Fernet instance derived from the app SECRET_KEY."""
    global _fernet_instance
    if _fernet_instance is None:
        from .config import settings
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=_SALT,
            iterations=100_000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(settings.SECRET_KEY.encode()))
        _fernet_instance = Fernet(key)
    return _fernet_instance


def encrypt(plaintext: str) -> str:
    """Encrypt a string. Returns a base64-encoded ciphertext string."""
    if not plaintext:
        return ""
    return _get_fernet().encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str) -> str:
    """Decrypt a ciphertext produced by encrypt(). Returns empty string on failure."""
    if not ciphertext:
        return ""
    try:
        return _get_fernet().decrypt(ciphertext.encode()).decode()
    except (InvalidToken, Exception) as exc:
        logger.warning("Failed to decrypt value: %s", exc)
        return ""
