"""
app/core/security.py
JWT creation/verification, password hashing, credential encryption.
"""
from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from uuid import UUID

from cryptography.fernet import Fernet
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

# ── Password hashing ──────────────────────────────────────────────────────────
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain: str) -> str:
    return pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


# ── JWT ───────────────────────────────────────────────────────────────────────
def _now() -> datetime:
    return datetime.now(timezone.utc)


def create_access_token(subject: str | UUID, extra: dict[str, Any] | None = None) -> str:
    expire = _now() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": str(subject), "exp": expire, "type": "access"}
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(subject: str | UUID) -> str:
    expire = _now() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    payload = {"sub": str(subject), "exp": expire, "type": "refresh"}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> dict[str, Any]:
    """Raises JWTError on invalid / expired token."""
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])


def verify_access_token(token: str) -> Optional[str]:
    """Returns subject (user_id) string or None."""
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            return None
        return payload.get("sub")
    except JWTError:
        return None


# ── Credential encryption (Fernet symmetric) ─────────────────────────────────
def _fernet() -> Fernet:
    key = settings.ENCRYPTION_KEY
    # Accept raw 32-byte string or already base64-url-encoded key
    try:
        return Fernet(key.encode() if isinstance(key, str) else key)
    except Exception:
        # Derive proper Fernet key from raw bytes
        raw = key.encode()[:32].ljust(32, b"\0")
        encoded = base64.urlsafe_b64encode(raw)
        return Fernet(encoded)


def encrypt_credentials(data: dict) -> str:
    """Serialise and encrypt a credentials dict to a string."""
    import json
    plain = json.dumps(data).encode()
    return _fernet().encrypt(plain).decode()


def decrypt_credentials(token: str) -> dict:
    """Decrypt and deserialise credentials string."""
    import json
    plain = _fernet().decrypt(token.encode())
    return json.loads(plain)


# ── Node API token ────────────────────────────────────────────────────────────
import hashlib
import secrets


def generate_node_token() -> tuple[str, str]:
    """Return (raw_token, hashed_token) for VPS node registration."""
    raw = secrets.token_urlsafe(48)
    hashed = hashlib.sha256(raw.encode()).hexdigest()
    return raw, hashed


def verify_node_token(raw: str, hashed: str) -> bool:
    return hashlib.sha256(raw.encode()).hexdigest() == hashed
