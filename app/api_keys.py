# =============================================================================
# PyBotchi - API Key Management
# Author: Cavin Otieno
# =============================================================================

import os
import secrets
import hashlib
import logging
from typing import Optional, Dict, List
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


# =============================================================================
# API Key Models
# =============================================================================

@dataclass
class APIKey:
    """Represents an API key."""

    key_id: str  # Public identifier (e.g., "pk_abc123")
    key_hash: str  # Hashed version for storage
    name: str  # Human-readable name
    user_id: Optional[str] = None
    tier: str = "free"  # free, standard, premium, enterprise
    rate_limit: int = 30  # requests per minute
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_used: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    is_active: bool = True
    permissions: List[str] = field(default_factory=list)

    def to_dict(self, include_key: bool = False) -> Dict:
        """Convert to dictionary."""
        result = {
            "key_id": self.key_id,
            "name": self.name,
            "user_id": self.user_id,
            "tier": self.tier,
            "rate_limit": self.rate_limit,
            "created_at": self.created_at.isoformat(),
            "last_used": self.last_used.isoformat() if self.last_used else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "is_active": self.is_active,
            "permissions": self.permissions
        }
        return result

    def is_valid(self) -> bool:
        """Check if key is valid and not expired."""
        if not self.is_active:
            return False

        if self.expires_at and datetime.now(timezone.utc) > self.expires_at:
            return False

        return True


# =============================================================================
# API Key Manager
# =============================================================================

class APIKeyManager:
    """
    Manages API keys for authentication and rate limiting.
    Keys are stored in memory (use Redis/DB for production).
    """

    def __init__(self):
        self._keys: Dict[str, APIKey] = {}  # key_id -> APIKey
        self._key_hashes: Dict[str, str] = {}  # hash -> key_id

    def generate_key(
        self,
        name: str,
        user_id: Optional[str] = None,
        tier: str = "free",
        expires_in_days: Optional[int] = None,
        permissions: Optional[List[str]] = None
    ) -> tuple[str, APIKey]:
        """
        Generate a new API key.

        Args:
            name: Human-readable name for the key
            user_id: Associated user ID
            tier: Rate limit tier
            expires_in_days: Days until expiration (None = never)
            permissions: List of permission strings

        Returns:
            Tuple of (plaintext_key, APIKey object)
            The plaintext key is only shown once!
        """
        # Generate random key
        key_id = f"pk_{secrets.token_hex(8)}"
        secret_part = secrets.token_hex(24)
        plaintext_key = f"{key_id}_{secret_part}"

        # Hash for storage
        key_hash = hashlib.sha256(plaintext_key.encode()).hexdigest()

        # Set expiration
        expires_at = None
        if expires_in_days:
            expires_at = datetime.now(timezone.utc) + timedelta(days=expires_in_days)

        # Get rate limit based on tier
        rate_limits = {
            "free": 30,
            "standard": 100,
            "premium": 500,
            "enterprise": 2000
        }
        rate_limit = rate_limits.get(tier, 30)

        # Create API key object
        api_key = APIKey(
            key_id=key_id,
            key_hash=key_hash,
            name=name,
            user_id=user_id,
            tier=tier,
            rate_limit=rate_limit,
            expires_at=expires_at,
            permissions=permissions or ["read", "write"]
        )

        # Store
        self._keys[key_id] = api_key
        self._key_hashes[key_hash] = key_id

        logger.info(f"Generated API key: {key_id} for {name}")
        return plaintext_key, api_key

    def validate_key(self, plaintext_key: str) -> Optional[APIKey]:
        """
        Validate an API key.

        Args:
            plaintext_key: The full API key string

        Returns:
            APIKey object if valid, None otherwise
        """
        if not plaintext_key:
            return None

        # Hash the provided key
        key_hash = hashlib.sha256(plaintext_key.encode()).hexdigest()

        # Look up by hash
        key_id = self._key_hashes.get(key_hash)
        if not key_id:
            return None

        api_key = self._keys.get(key_id)
        if not api_key:
            return None

        # Check validity
        if not api_key.is_valid():
            logger.warning(f"Invalid API key attempted: {api_key.key_id}")
            return None

        # Update last used
        api_key.last_used = datetime.now(timezone.utc)

        return api_key

    def get_key(self, key_id: str) -> Optional[APIKey]:
        """Get API key by ID."""
        return self._keys.get(key_id)

    def revoke_key(self, key_id: str) -> bool:
        """
        Revoke an API key.

        Returns:
            True if revoked, False if not found
        """
        api_key = self._keys.get(key_id)
        if not api_key:
            return False

        api_key.is_active = False
        del self._keys[key_id]
        del self._key_hashes[api_key.key_hash]

        logger.info(f"Revoked API key: {key_id}")
        return True

    def list_keys(self, user_id: Optional[str] = None) -> List[APIKey]:
        """List all API keys, optionally filtered by user."""
        keys = list(self._keys.values())

        if user_id:
            keys = [k for k in keys if k.user_id == user_id]

        return keys

    def get_usage_stats(self, key_id: str) -> Optional[Dict]:
        """Get usage statistics for a key."""
        api_key = self._keys.get(key_id)
        if not api_key:
            return None

        return {
            "key_id": api_key.key_id,
            "name": api_key.name,
            "tier": api_key.tier,
            "rate_limit": api_key.rate_limit,
            "last_used": api_key.last_used.isoformat() if api_key.last_used else None,
            "created_at": api_key.created_at.isoformat(),
            "is_active": api_key.is_active
        }

    def cleanup_expired(self):
        """Remove expired keys."""
        now = datetime.now(timezone.utc)
        expired = []

        for key_id, api_key in self._keys.items():
            if api_key.expires_at and now > api_key.expires_at:
                expired.append(key_id)

        for key_id in expired:
            api_key = self._keys[key_id]
            del self._key_hashes[api_key.key_hash]
            del self._keys[key_id]

        if expired:
            logger.info(f"Cleaned up {len(expired)} expired API keys")


# =============================================================================
# Global API Key Manager Instance
# =============================================================================

_api_key_manager: Optional[APIKeyManager] = None


def get_api_key_manager() -> APIKeyManager:
    """Get or create the global API key manager."""
    global _api_key_manager

    if _api_key_manager is None:
        _api_key_manager = APIKeyManager()

    return _api_key_manager


# =============================================================================
# API Key Validation Dependency
# =============================================================================

from fastapi import HTTPException, status, Header

async def require_api_key(
    x_api_key: str = Header(None, description="API key for authentication")
) -> APIKey:
    """
    FastAPI dependency to require and validate an API key.

    Usage:
        @app.post("/protected")
        async def protected_endpoint(api_key: APIKey = Depends(require_api_key)):
            ...
    """
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key required"
        )

    manager = get_api_key_manager()
    key = manager.validate_key(x_api_key)

    if not key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired API key"
        )

    return key


def require_permission(permission: str):
    """
    FastAPI dependency factory to require a specific permission.

    Usage:
        @app.post("/admin")
        async def admin_endpoint(
            api_key: APIKey = Depends(require_api_key),
            _: None = Depends(require_permission("admin"))
        ):
            ...
    """
    async def dependency(api_key: APIKey = Depends(require_api_key)):
        if permission not in api_key.permissions and "admin" not in api_key.permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission '{permission}' required"
            )
        return api_key

    return dependency
