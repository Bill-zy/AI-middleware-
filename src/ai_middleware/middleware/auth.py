"""Authentication middleware for API key and JWT validation."""

import hashlib
import base64
import json
import time
import secrets
from typing import Optional
from fastapi import HTTPException, Request, Depends
from fastapi.security import APIKeyHeader

from ai_middleware.config.settings import get_settings


settings = get_settings()

# Security scheme objects (placeholders for potential future use)
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
jwt_token_header = APIKeyHeader(name="Authorization", auto_error=False)


class JWTValidationError(Exception):
    """Exception raised for JWT validation errors."""
    pass


def _base64url_decode(data: str) -> bytes:
    """Decode base64url string to bytes."""
    # Add padding if needed
    remainder = len(data) % 4
    if remainder:
        data += "=" * (4 - remainder)
    return base64.urlsafe_b64decode(data)


def _base64url_encode(data: bytes) -> str:
    """Encode bytes to base64url string."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _create_signature(payload: str, secret: str, algorithm: str = "HS256") -> str:
    """Create JWT signature for HS256."""
    import hmac
    h = hmac.new(secret.encode("utf-8"), msg=payload.encode("utf-8"), digestmod="sha256")
    signature = h.digest()
    return _base64url_encode(signature)


def _verify_hs256(token: str, secret: str) -> dict:
    """Verify HS256 JWT token and return payload."""
    parts = token.split(".")
    if len(parts) != 3:
        raise JWTValidationError("Invalid token format")

    header_b64, payload_b64, signature_b64 = parts

    # Decode header to check algorithm
    header = json.loads(_base64url_decode(header_b64).decode("utf-8"))
    if header.get("alg", "HS256") != "HS256":
        raise JWTValidationError(f"Unsupported algorithm: {header.get('alg')}")

    # Verify signature
    expected_sig = _create_signature(f"{header_b64}.{payload_b64}", secret)
    if expected_sig != signature_b64:
        raise JWTValidationError("Invalid signature")

    # Decode payload
    payload = json.loads(_base64url_decode(payload_b64).decode("utf-8"))

    # Check expiration
    if "exp" in payload and payload["exp"] < time.time():
        raise JWTValidationError("Token expired")

    return payload


class APIKeyAuthMiddleware:
    """Middleware for API key authentication."""

    def __init__(self, app, exempt_paths: list[str] | None = None):
        """Initialize the API key auth middleware.

        Args:
            app: The ASGI application
            exempt_paths: List of paths that don't require authentication
        """
        self.app = app
        self.exempt_paths = exempt_paths or ["/health", "/docs", "/openapi.json", "/redoc", "/"]

    async def __call__(self, scope, receive, send):
        """Process the request and validate API key.

        Args:
            scope: The ASGI scope
            receive: The ASGI receive
            send: The ASGI send
        """
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope["path"]

        # Skip auth for exempt paths
        if any(path.startswith(exempt) for exempt in self.exempt_paths):
            await self.app(scope, receive, send)
            return

        # Check for API key in headers
        headers = dict(scope.get("headers", []))
        auth_header = headers.get(b"x-api-key") or headers.get(b"authorization")

        if not auth_header:
            # Return 401
            async def send_401(message):
                if message["type"] == "http.response.start":
                    await send({
                        **message,
                        "status": 401,
                        "headers": [
                            (b"content-type", b"application/json"),
                            (b"www-authenticate", b'ApiKey'),
                        ],
                    })
                else:
                    await send(message)

            await send_401({
                "type": "http.response.start",
                "status": 401,
                "headers": [(b"content-type", b"application/json")],
            })
            await send({
                "type": "http.response.body",
                "body": b'{"detail": "API key required"}',
            })
            return

        # Validate API key
        auth_value = auth_header.decode() if isinstance(auth_header, bytes) else auth_header

        # Support "Bearer <key>" format
        if auth_value.startswith("Bearer "):
            api_key = auth_value[7:]
        else:
            api_key = auth_value

        # Validate against settings
        if not self._validate_api_key(api_key):
            await send_401({
                "type": "http.response.start",
                "status": 401,
                "headers": [(b"content-type", b"application/json")],
            })
            await send({
                "type": "http.response.body",
                "body": b'{"detail": "Invalid API key"}',
            })
            return

        # Store validated key in scope
        scope["state"] = scope.get("state", {})
        scope["state"]["api_key"] = api_key

        await self.app(scope, receive, send)

    def _validate_api_key(self, api_key: str) -> bool:
        """Validate an API key against configured keys.

        Args:
            api_key: The API key to validate

        Returns:
            True if valid, False otherwise
        """
        # If no API keys configured, allow all
        if not settings.api_keys:
            return True

        return api_key in settings.api_keys


class JWTAuthMiddleware:
    """Middleware for JWT token authentication."""

    def __init__(
        self,
        app,
        exempt_paths: list[str] | None = None,
        secret_key: str | None = None,
        algorithm: str = "HS256",
    ):
        """Initialize the JWT auth middleware.

        Args:
            app: The ASGI application
            exempt_paths: List of paths that don't require authentication
            secret_key: Secret key for JWT validation
            algorithm: JWT algorithm
        """
        self.app = app
        self.exempt_paths = exempt_paths or ["/health", "/docs", "/openapi.json", "/redoc", "/"]
        self.secret_key = secret_key or settings.jwt_secret_key
        self.algorithm = algorithm

    async def __call__(self, scope, receive, send):
        """Process the request and validate JWT token.

        Args:
            scope: The ASGI scope
            receive: The ASGI receive
            send: The ASGI send
        """
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope["path"]

        # Skip auth for exempt paths
        if any(path.startswith(exempt) for exempt in self.exempt_paths):
            await self.app(scope, receive, send)
            return

        # Check for JWT token
        headers = dict(scope.get("headers", []))
        auth_header = headers.get(b"authorization")

        if not auth_header:
            await self._send_unauthorized(send, "Authorization header required")
            return

        auth_value = auth_header.decode() if isinstance(auth_header, bytes) else auth_header

        # Must be "Bearer <token>" format
        if not auth_value.startswith("Bearer "):
            await self._send_unauthorized(send, "Invalid authorization format")
            return

        token = auth_value[7:]

        # Validate JWT using HS256
        try:
            if self.algorithm == "HS256":
                payload = _verify_hs256(token, self.secret_key)
            else:
                raise JWTValidationError(f"Unsupported algorithm: {self.algorithm}")

            # Store user info in scope
            scope["state"] = scope.get("state", {})
            scope["state"]["user"] = payload.get("sub")
            scope["state"]["jwt_payload"] = payload

            await self.app(scope, receive, send)

        except JWTValidationError as e:
            await self._send_unauthorized(send, f"Invalid token: {str(e)}")

    async def _send_unauthorized(self, send, message: str) -> None:
        """Send 401 response.

        Args:
            send: The ASGI send function
            message: Error message
        """
        await send({
            "type": "http.response.start",
            "status": 401,
            "headers": [
                (b"content-type", b"application/json"),
                (b"www-authenticate", b'Bearer'),
            ],
        })
        await send({
            "type": "http.response.body",
            "body": f'{{"detail": "{message}"}}'.encode(),
        })


async def get_current_api_key(request: Request) -> str:
    """Dependency to get the current API key from request.

    Args:
        request: The FastAPI request

    Returns:
        The API key

    Raises:
        HTTPException: If no API key is present
    """
    api_key = getattr(request.state, "api_key", None)

    if not api_key:
        # Check header directly
        api_key = request.headers.get("X-API-Key") or request.headers.get("Authorization", "")

        if api_key.startswith("Bearer "):
            api_key = api_key[7:]

    if not api_key:
        raise HTTPException(status_code=401, detail="API key required")

    return api_key


async def get_current_user(request: Request) -> dict:
    """Dependency to get the current user from JWT payload.

    Args:
        request: The FastAPI request

    Returns:
        User info from JWT payload

    Raises:
        HTTPException: If no valid token
    """
    user = getattr(request.state, "user", None)
    payload = getattr(request.state, "jwt_payload", None)

    if not user or not payload:
        raise HTTPException(status_code=401, detail="Valid token required")

    return {"sub": user, "payload": payload}


def create_api_key(prefix: str = "sk", length: int = 32) -> str:
    """Generate a new API key.

    Args:
        prefix: Prefix for the key
        length: Length of random part

    Returns:
        Generated API key
    """
    random_part = secrets.token_urlsafe(length)
    return f"{prefix}_{random_part}"


def hash_api_key(api_key: str) -> str:
    """Hash an API key for secure storage.

    Args:
        api_key: The plaintext API key

    Returns:
        Hashed key
    """
    return hashlib.sha256(api_key.encode()).hexdigest()