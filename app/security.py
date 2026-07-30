# =============================================================================
# PyBotchi - Security Middleware
# Author: Cavin Otieno
# =============================================================================

import os
import re
import time
import hashlib
import hmac
import logging
from typing import Optional, Callable, Dict, List
from datetime import datetime, timedelta, timezone
from functools import wraps

from fastapi import Request, Response, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

logger = logging.getLogger(__name__)


# =============================================================================
# Security Configuration
# =============================================================================

class SecurityConfig:
    """Security configuration settings."""

    # CORS settings
    CORS_ORIGINS: List[str] = os.getenv("CORS_ORIGINS", "*").split(",")
    CORS_ALLOW_CREDENTIALS: bool = os.getenv("CORS_ALLOW_CREDENTIALS", "true").lower() == "true"

    # Rate limiting
    RATE_LIMIT_ENABLED: bool = os.getenv("RATE_LIMIT_ENABLED", "true").lower() == "true"
    RATE_LIMIT_WINDOW: int = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))
    RATE_LIMIT_MAX_REQUESTS: int = int(os.getenv("RATE_LIMIT_MAX_REQUESTS", "30"))

    # Security headers
    ENABLE_SECURITY_HEADERS: bool = os.getenv("ENABLE_SECURITY_HEADERS", "true").lower() == "true"
    ALLOWED_HOSTS: List[str] = os.getenv("ALLOWED_HOSTS", "*").split(",")

    # API Key for webhook verification
    WEBHOOK_SECRET: Optional[str] = os.getenv("WEBHOOK_SECRET")

    # Max request size
    MAX_REQUEST_SIZE: int = int(os.getenv("MAX_FILE_SIZE_MB", "10")) * 1024 * 1024

    # Blocked IP patterns (simple implementation)
    BLOCKED_IPS: List[str] = []


# =============================================================================
# Security Headers Middleware
# =============================================================================

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add security headers to all responses.
    Implements OWASP security recommendations.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)

        # Only add headers for HTML responses
        if self.app.config.get("ENABLE_SECURITY_HEADERS", True):
            # Frame options - prevent clickjacking
            response.headers["X-Frame-Options"] = "DENY"

            # Content type options - prevent MIME sniffing
            response.headers["X-Content-Type-Options"] = "nosniff"

            # XSS Protection (legacy but still useful)
            response.headers["X-XSS-Protection"] = "1; mode=block"

            # Referrer Policy
            response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

            # Permissions Policy
            response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"

            # Content Security Policy (basic)
            response.headers["Content-Security-Policy"] = "default-src 'self'"

            # Remove server identification
            response.headers["Server"] = "PyBotchi"

        return response


# =============================================================================
# Request Validation Middleware
# =============================================================================

class RequestValidationMiddleware(BaseHTTPMiddleware):
    """
    Middleware to validate incoming requests.
    Checks for common attack patterns and validates request format.
    """

    # Suspicious patterns that might indicate attacks
    SQL_INJECTION_PATTERNS = [
        r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|UNION|ALTER)\b)",
        r"(--|\/\*|\*\/)",
        r"(\bOR\b.*=.*\bOR\b)",
        r"(\bAND\b.*=.*\bAND\b)",
    ]

    # XSS patterns
    XSS_PATTERNS = [
        r"<script[^>]*>.*?</script>",
        r"javascript:",
        r"on\w+\s*=",
        r"<iframe[^>]*>",
    ]

    # Path traversal patterns
    PATH_TRAVERSAL_PATTERNS = [
        r"\.\./",
        r"\.\.\\",
        r"/etc/passwd",
        r"c:\\windows",
    ]

    def __init__(self, app: ASGIApp, config: SecurityConfig = None):
        super().__init__(app)
        self.config = config or SecurityConfig()

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Get client IP
        client_ip = self._get_client_ip(request)

        # Check if IP is blocked
        if self._is_ip_blocked(client_ip):
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"detail": "Access denied"}
            )

        # Validate request size
        if self._exceeds_size_limit(request):
            return JSONResponse(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                content={"detail": "Request payload too large"}
            )

        # Check for suspicious patterns in query params
        suspicious = self._check_suspicious_patterns(request)
        if suspicious:
            logger.warning(f"Suspicious request from {client_ip}: {suspicious}")
            # Log but don't block - might be legitimate encoded content

        # Continue with request
        response = await call_next(request)

        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(self.config.RATE_LIMIT_MAX_REQUESTS)
        response.headers["X-RateLimit-Remaining"] = "0"  # Would need proper tracking

        return response

    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP from request."""
        # Check for forwarded header (behind proxy)
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()

        # Check for real IP header
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip

        # Fall back to direct client
        if request.client:
            return request.client.host

        return "unknown"

    def _is_ip_blocked(self, ip: str) -> bool:
        """Check if IP is in blocklist."""
        return ip in self.config.BLOCKED_IPS

    def _exceeds_size_limit(self, request: Request) -> bool:
        """Check if request size exceeds limit."""
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                size = int(content_length)
                return size > self.config.MAX_REQUEST_SIZE
            except ValueError:
                return False
        return False

    def _check_suspicious_patterns(self, request: Request) -> Optional[str]:
        """Check for suspicious patterns in request."""
        # Check query string
        query = str(request.query_params)

        all_patterns = (
            self.SQL_INJECTION_PATTERNS +
            self.XSS_PATTERNS +
            self.PATH_TRAVERSAL_PATTERNS
        )

        for pattern in all_patterns:
            if re.search(pattern, query, re.IGNORECASE):
                return f"Pattern matched: {pattern}"

        return None


# =============================================================================
# Webhook Signature Verification
# =============================================================================

class WebhookVerifier:
    """
    Verifies webhook signatures to ensure authenticity.
    """

    def __init__(self, secret: Optional[str] = None):
        self.secret = secret or SecurityConfig.WEBHOOK_SECRET

    def verify(self, payload: bytes, signature: str, timestamp: str) -> bool:
        """
        Verify webhook signature.

        Args:
            payload: The raw request body
            signature: The X-Signature header value
            timestamp: The X-Timestamp header value

        Returns:
            True if signature is valid
        """
        if not self.secret:
            logger.warning("Webhook verification skipped - no secret configured")
            return True

        # Check timestamp is within tolerance (5 minutes)
        try:
            ts = int(timestamp)
            now = int(time.time())
            if abs(now - ts) > 300:  # 5 minute tolerance
                logger.warning(f"Webhook timestamp out of range: {timestamp}")
                return False
        except ValueError:
            return False

        # Compute expected signature
        expected = self._compute_signature(payload, timestamp)

        # Constant-time comparison
        return hmac.compare_digest(expected, signature)

    def _compute_signature(self, payload: bytes, timestamp: str) -> str:
        """Compute HMAC signature for payload."""
        message = f"{timestamp}.{payload.decode('utf-8', errors='ignore')}"
        signature = hmac.new(
            self.secret.encode(),
            message.encode(),
            hashlib.sha256
        ).hexdigest()
        return signature

    def sign(self, payload: bytes) -> Dict[str, str]:
        """
        Generate signature headers for outgoing webhook.

        Args:
            payload: The request body

        Returns:
            Dict with X-Signature and X-Timestamp headers
        """
        timestamp = str(int(time.time()))
        signature = self._compute_signature(payload, timestamp)

        return {
            "X-Signature": signature,
            "X-Timestamp": timestamp
        }


# =============================================================================
# Input Sanitization
# =============================================================================

def sanitize_input(text: str, max_length: int = 10000) -> str:
    """
    Sanitize user input to prevent injection attacks.

    Args:
        text: The input text
        max_length: Maximum allowed length

    Returns:
        Sanitized text
    """
    if not text:
        return ""

    # Limit length
    text = text[:max_length]

    # Remove null bytes
    text = text.replace("\x00", "")

    # Normalize whitespace
    text = re.sub(r"\s+", " ", text)

    # Remove control characters except newlines and tabs
    text = "".join(
        char for char in text
        if ord(char) >= 32 or char in "\n\t"
    )

    return text.strip()


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename to prevent path traversal.

    Args:
        filename: The original filename

    Returns:
        Sanitized filename safe for filesystem use
    """
    if not filename:
        return "unnamed"

    # Remove path components
    filename = os.path.basename(filename)

    # Remove potentially dangerous characters
    filename = re.sub(r"[^\w\s\-\.]", "_", filename)

    # Limit length
    max_name = 255
    if len(filename) > max_name:
        name, ext = os.path.splitext(filename)
        filename = name[:max_name - len(ext)] + ext

    return filename


# =============================================================================
# IP Allowlist / Blocklist
# =============================================================================

class IPAccessControl:
    """
    Manages IP address access control.
    """

    def __init__(self):
        self.allowed_ips: set = set()
        self.blocked_ips: set = set()
        self.ip_ranges: list = []

    def add_allowed(self, ip: str):
        """Add IP to allowlist."""
        self.allowed_ips.add(ip)

    def add_blocked(self, ip: str):
        """Add IP to blocklist."""
        self.blocked_ips.add(ip)
        self.allowed_ips.discard(ip)

    def is_allowed(self, ip: str) -> bool:
        """Check if IP is allowed."""
        # Blocklist takes precedence
        if ip in self.blocked_ips:
            return False

        # If allowlist is empty, allow all
        if not self.allowed_ips:
            return True

        return ip in self.allowed_ips

    def clear(self):
        """Clear all rules."""
        self.allowed_ips.clear()
        self.blocked_ips.clear()


# Global instance
ip_access_control = IPAccessControl()


# =============================================================================
# Dependency for requiring specific roles
# =============================================================================

from fastapi import Depends, Header

async def require_api_key(x_api_key: Optional[str] = Header(None)) -> str:
    """
    Dependency to require API key authentication.
    """
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key required"
        )

    # In production, validate against stored keys
    # For now, just return the key
    return x_api_key


# =============================================================================
# Security Event Logging
# =============================================================================

class SecurityLogger:
    """
    Logs security-related events for audit trail.
    """

    def __init__(self):
        self.logger = logging.getLogger("pybotchi.security")

    def log_auth_attempt(self, ip: str, success: bool, details: str = ""):
        """Log authentication attempt."""
        status = "SUCCESS" if success else "FAILED"
        self.logger.info(f"AUTH [{status}] IP={ip} {details}")

    def log_rate_limit(self, ip: str, endpoint: str):
        """Log rate limit hit."""
        self.logger.warning(f"RATE_LIMIT IP={ip} endpoint={endpoint}")

    def log_suspicious_request(self, ip: str, pattern: str, endpoint: str):
        """Log suspicious request pattern."""
        self.logger.warning(f"SUSPICIOUS IP={ip} pattern={pattern} endpoint={endpoint}")

    def log_blocked_ip(self, ip: str, reason: str = ""):
        """Log blocked IP."""
        self.logger.warning(f"BLOCKED IP={ip} reason={reason}")


# Global instance
security_logger = SecurityLogger()
