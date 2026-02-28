"""
tests/test_security.py
Unit tests for all security utilities.
No database or HTTP required.
"""
from __future__ import annotations

import time
import uuid
from unittest.mock import patch

import pytest

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_access_token,
    hash_password,
    verify_password,
    encrypt_credentials,
    decrypt_credentials,
    generate_node_token,
    verify_node_token,
)


class TestPasswordHashing:
    def test_hash_is_not_plaintext(self):
        hashed = hash_password("MyPassword123!")
        assert hashed != "MyPassword123!"
        assert len(hashed) > 20

    def test_correct_password_verifies(self):
        pw = "CorrectHorseBattery"
        assert verify_password(pw, hash_password(pw)) is True

    def test_wrong_password_fails(self):
        hashed = hash_password("correct")
        assert verify_password("incorrect", hashed) is False

    def test_empty_password_hashes(self):
        hashed = hash_password("")
        assert verify_password("", hashed) is True

    def test_different_passwords_different_hashes(self):
        h1 = hash_password("Password1")
        h2 = hash_password("Password1")
        # bcrypt uses random salt — same password yields different hash
        assert h1 != h2


class TestJWT:
    def test_access_token_round_trip(self):
        uid = str(uuid.uuid4())
        token = create_access_token(uid)
        result = verify_access_token(token)
        assert result == uid

    def test_refresh_token_not_valid_as_access(self):
        uid = str(uuid.uuid4())
        refresh = create_refresh_token(uid)
        result = verify_access_token(refresh)
        assert result is None   # type mismatch

    def test_garbage_token_returns_none(self):
        assert verify_access_token("not.a.jwt") is None
        assert verify_access_token("") is None
        assert verify_access_token("a.b.c") is None

    def test_tampered_signature_fails(self):
        token = create_access_token(str(uuid.uuid4()))
        header_payload, _, sig = token.rpartition(".")
        tampered = f"{header_payload}.invalidsignature"
        assert verify_access_token(tampered) is None

    def test_token_carries_subject(self):
        uid = str(uuid.uuid4())
        token = create_access_token(uid)
        payload = decode_token(token)
        assert payload["sub"] == uid
        assert payload["type"] == "access"

    def test_expired_token_fails(self):
        """Simulate expiry by patching ACCESS_TOKEN_EXPIRE_MINUTES to 0."""
        with patch("app.core.security.settings") as mock_settings:
            mock_settings.ACCESS_TOKEN_EXPIRE_MINUTES = -1   # already expired
            mock_settings.ALGORITHM = "HS256"
            mock_settings.SECRET_KEY = "test-secret-key-32-bytes-minimum!!"
            expired_token = create_access_token(str(uuid.uuid4()))

        # Verify using real settings — should fail due to expiry
        result = verify_access_token(expired_token)
        assert result is None

    def test_extra_claims_in_token(self):
        uid = str(uuid.uuid4())
        token = create_access_token(uid, extra={"role": "admin", "biz": "abc"})
        payload = decode_token(token)
        assert payload["role"] == "admin"
        assert payload["biz"] == "abc"


class TestCredentialEncryption:
    def test_encrypt_decrypt_roundtrip(self):
        creds = {"api_key": "sk-12345", "secret": "top_secret", "nested": {"a": 1}}
        encrypted = encrypt_credentials(creds)
        decrypted = decrypt_credentials(encrypted)
        assert decrypted == creds

    def test_encrypted_value_is_string(self):
        encrypted = encrypt_credentials({"key": "value"})
        assert isinstance(encrypted, str)

    def test_plaintext_not_in_ciphertext(self):
        creds = {"api_key": "SUPERSECRET_DO_NOT_LEAK"}
        encrypted = encrypt_credentials(creds)
        assert "SUPERSECRET_DO_NOT_LEAK" not in encrypted

    def test_different_calls_produce_different_ciphertexts(self):
        creds = {"key": "value"}
        enc1 = encrypt_credentials(creds)
        enc2 = encrypt_credentials(creds)
        # Fernet includes random IV — ciphertexts differ even for same input
        assert enc1 != enc2

    def test_tampered_ciphertext_raises(self):
        encrypted = encrypt_credentials({"key": "value"})
        tampered = encrypted[:-10] + "XXXXXXXXXX"
        with pytest.raises(Exception):
            decrypt_credentials(tampered)


class TestNodeToken:
    def test_generate_returns_tuple(self):
        raw, hashed = generate_node_token()
        assert isinstance(raw, str)
        assert isinstance(hashed, str)
        assert len(raw) > 20
        assert len(hashed) == 64   # SHA-256 hex digest

    def test_verify_correct_token(self):
        raw, hashed = generate_node_token()
        assert verify_node_token(raw, hashed) is True

    def test_verify_wrong_token(self):
        _, hashed = generate_node_token()
        assert verify_node_token("wrong_token", hashed) is False

    def test_tokens_are_unique(self):
        raw1, _ = generate_node_token()
        raw2, _ = generate_node_token()
        assert raw1 != raw2
