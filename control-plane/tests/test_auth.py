"""
tests/test_auth.py
Unit tests for authentication service.
"""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from app.core.security import hash_password, verify_password, create_access_token, verify_access_token


class TestPasswordHashing:
    def test_hash_and_verify(self):
        plain = "SecurePass123!"
        hashed = hash_password(plain)
        assert hashed != plain
        assert verify_password(plain, hashed)

    def test_wrong_password_fails(self):
        hashed = hash_password("correct_password")
        assert not verify_password("wrong_password", hashed)


class TestJWT:
    def test_create_and_verify_access_token(self):
        user_id = str(uuid4())
        token = create_access_token(user_id)
        assert token is not None
        verified_id = verify_access_token(token)
        assert verified_id == user_id

    def test_invalid_token_returns_none(self):
        result = verify_access_token("not.a.real.token")
        assert result is None

    def test_tampered_token_returns_none(self):
        token = create_access_token(str(uuid4()))
        tampered = token[:-5] + "XXXXX"
        assert verify_access_token(tampered) is None


class TestCredentialEncryption:
    def test_encrypt_decrypt_roundtrip(self):
        from app.core.security import encrypt_credentials, decrypt_credentials
        creds = {"api_key": "sk-test-12345", "secret": "my_secret"}
        encrypted = encrypt_credentials(creds)
        assert isinstance(encrypted, str)
        assert "api_key" not in encrypted  # must not be plaintext
        decrypted = decrypt_credentials(encrypted)
        assert decrypted == creds
