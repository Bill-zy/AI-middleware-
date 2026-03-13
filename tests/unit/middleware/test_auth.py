"""Unit tests for auth middleware."""

import pytest
import time

from ai_middleware.middleware.auth import (
    APIKeyAuthMiddleware,
    JWTAuthMiddleware,
    _verify_hs256,
    create_api_key,
    hash_api_key,
    JWTValidationError,
)


class TestVerifyHS256:
    """Tests for HS256 JWT verification."""

    def test_valid_token_creation_and_verify(self):
        """Test creating and verifying a valid JWT."""
        import base64
        import json
        import hmac

        # Create a simple JWT manually
        header = {"alg": "HS256", "typ": "JWT"}
        payload = {"sub": "user123", "exp": int(time.time()) + 3600}

        header_b64 = base64.urlsafe_b64encode(json.dumps(header).encode()).rstrip(b"=").decode()
        payload_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode()).rstrip(b"=").decode()

        # Create signature
        key = "test-secret"
        message = f"{header_b64}.{payload_b64}"
        signature = hmac.new(key.encode(), msg=message.encode(), digestmod="sha256").digest()
        signature_b64 = base64.urlsafe_b64encode(signature).rstrip(b"=").decode()

        token = f"{header_b64}.{payload_b64}.{signature_b64}"

        # Verify
        result = _verify_hs256(token, key)
        assert result["sub"] == "user123"

    def test_expired_token(self):
        """Test expired token raises error."""
        import base64
        import json
        import hmac

        header = {"alg": "HS256", "typ": "JWT"}
        # Already expired
        payload = {"sub": "user123", "exp": int(time.time()) - 3600}

        header_b64 = base64.urlsafe_b64encode(json.dumps(header).encode()).rstrip(b"=").decode()
        payload_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode()).rstrip(b"=").decode()

        key = "test-secret"
        message = f"{header_b64}.{payload_b64}"
        signature = hmac.new(key.encode(), msg=message.encode(), digestmod="sha256").digest()
        signature_b64 = base64.urlsafe_b64encode(signature).rstrip(b"=").decode()

        token = f"{header_b64}.{payload_b64}.{signature_b64}"

        with pytest.raises(JWTValidationError) as exc:
            _verify_hs256(token, key)
        assert "expired" in str(exc.value).lower()

    def test_invalid_signature(self):
        """Test invalid signature raises error."""
        import base64
        import json

        header = {"alg": "HS256", "typ": "JWT"}
        payload = {"sub": "user123", "exp": int(time.time()) + 3600}

        header_b64 = base64.urlsafe_b64encode(json.dumps(header).encode()).rstrip(b"=").decode()
        payload_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode()).rstrip(b"=").decode()

        # Wrong signature
        token = f"{header_b64}.{payload_b64}.invalid_signature"

        with pytest.raises(JWTValidationError) as exc:
            _verify_hs256(token, "test-secret")
        assert "signature" in str(exc.value).lower()

    def test_invalid_format(self):
        """Test invalid token format raises error."""
        with pytest.raises(JWTValidationError) as exc:
            _verify_hs256("not-a-valid-token", "secret")
        assert "format" in str(exc.value).lower()


class TestCreateApiKey:
    """Tests for API key creation."""

    def test_default_length(self):
        """Test creating key with default length."""
        key = create_api_key()
        assert key.startswith("sk_")
        # Default length should be substantial
        assert len(key) > 30

    def test_custom_prefix(self):
        """Test creating key with custom prefix."""
        key = create_api_key(prefix="test")
        assert key.startswith("test_")

    def test_custom_length(self):
        """Test creating key with custom length."""
        key = create_api_key(length=16)
        assert len(key) > 20  # prefix + length


class TestHashApiKey:
    """Tests for API key hashing."""

    def test_consistent_hashing(self):
        """Test same key produces same hash."""
        key = "test-key-123"
        assert hash_api_key(key) == hash_api_key(key)

    def test_different_hashes(self):
        """Test different keys produce different hashes."""
        key1 = "test-key-123"
        key2 = "test-key-456"
        assert hash_api_key(key1) != hash_api_key(key2)

    def test_hash_is_sha256(self):
        """Test hash is proper SHA256 hex."""
        import hashlib
        key = "test-key"
        expected = hashlib.sha256(key.encode()).hexdigest()
        assert hash_api_key(key) == expected