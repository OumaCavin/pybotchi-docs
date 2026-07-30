# =============================================================================
# PyBotchi - User Management
# Author: Cavin Otieno
# =============================================================================

import os
import logging
from typing import Optional, Dict, List
from datetime import datetime, timezone
from dataclasses import dataclass, field
import secrets

logger = logging.getLogger(__name__)


# =============================================================================
# User Models
# =============================================================================

@dataclass
class User:
    """Represents a user in the system."""

    id: str
    username: str
    email: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_login: Optional[datetime] = None
    is_active: bool = True
    is_admin: bool = False
    metadata: Dict = field(default_factory=dict)

    def to_dict(self, include_sensitive: bool = False) -> Dict:
        """Convert to dictionary."""
        result = {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "created_at": self.created_at.isoformat(),
            "last_login": self.last_login.isoformat() if self.last_login else None,
            "is_active": self.is_active,
            "is_admin": self.is_admin
        }
        if include_sensitive:
            result["metadata"] = self.metadata
        return result


@dataclass
class UserQuota:
    """User quota and usage tracking."""

    user_id: str
    tier: str = "free"  # free, standard, premium, enterprise
    monthly_requests_limit: int = 1000
    monthly_tokens_limit: int = 100000
    storage_limit_mb: int = 100

    # Usage counters
    requests_used: int = 0
    tokens_used: int = 0
    storage_used_mb: float = 0
    reset_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            "user_id": self.user_id,
            "tier": self.tier,
            "monthly_requests_limit": self.monthly_requests_limit,
            "monthly_tokens_limit": self.monthly_tokens_limit,
            "storage_limit_mb": self.storage_limit_mb,
            "requests_used": self.requests_used,
            "requests_remaining": max(0, self.monthly_requests_limit - self.requests_used),
            "tokens_used": self.tokens_used,
            "tokens_remaining": max(0, self.monthly_tokens_limit - self.tokens_used),
            "storage_used_mb": self.storage_used_mb,
            "storage_remaining_mb": max(0, self.storage_limit_mb - self.storage_used_mb),
            "reset_at": self.reset_at.isoformat()
        }


# =============================================================================
# User Manager
# =============================================================================

class UserManager:
    """
    Manages users and their quotas.
    In production, this would use a database.
    """

    def __init__(self):
        self._users: Dict[str, User] = {}
        self._usernames: Dict[str, str] = {}  # username -> user_id
        self._emails: Dict[str, str] = {}  # email -> user_id
        self._quotas: Dict[str, UserQuota] = {}

        # Quota limits by tier
        self._tier_limits = {
            "free": {
                "requests": 1000,
                "tokens": 100000,
                "storage_mb": 100
            },
            "standard": {
                "requests": 10000,
                "tokens": 1000000,
                "storage_mb": 1000
            },
            "premium": {
                "requests": 100000,
                "tokens": 10000000,
                "storage_mb": 10000
            },
            "enterprise": {
                "requests": -1,  # unlimited
                "tokens": -1,
                "storage_mb": 100000
            }
        }

    def create_user(
        self,
        username: str,
        email: str,
        password: Optional[str] = None,
        is_admin: bool = False,
        tier: str = "free"
    ) -> User:
        """
        Create a new user.

        Args:
            username: Unique username
            email: User email
            password: Optional password (hashed in production)
            is_admin: Admin flag
            tier: Subscription tier

        Returns:
            Created User object
        """
        # Generate user ID
        user_id = f"usr_{secrets.token_hex(8)}"

        # Check uniqueness
        if username in self._usernames:
            raise ValueError(f"Username {username} already exists")
        if email in self._emails:
            raise ValueError(f"Email {email} already exists")

        # Create user
        user = User(
            id=user_id,
            username=username,
            email=email,
            is_admin=is_admin
        )

        # Store
        self._users[user_id] = user
        self._usernames[username] = user_id
        self._emails[email] = user_id

        # Create quota
        self._create_quota(user_id, tier)

        logger.info(f"Created user: {username} ({user_id})")
        return user

    def get_user(self, user_id: str) -> Optional[User]:
        """Get user by ID."""
        return self._users.get(user_id)

    def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username."""
        user_id = self._usernames.get(username)
        return self._users.get(user_id) if user_id else None

    def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        user_id = self._emails.get(email)
        return self._users.get(user_id) if user_id else None

    def update_user(self, user_id: str, **kwargs) -> Optional[User]:
        """Update user attributes."""
        user = self._users.get(user_id)
        if not user:
            return None

        for key, value in kwargs.items():
            if hasattr(user, key) and key not in ["id", "created_at"]:
                setattr(user, key, value)

        logger.info(f"Updated user: {user_id}")
        return user

    def delete_user(self, user_id: str) -> bool:
        """Delete a user."""
        user = self._users.get(user_id)
        if not user:
            return False

        # Remove from indexes
        del self._usernames[user.username]
        del self._emails[user.email]
        del self._users[user_id]
        del self._quotas[user_id]

        logger.info(f"Deleted user: {user_id}")
        return True

    def list_users(self, include_inactive: bool = False) -> List[User]:
        """List all users."""
        users = list(self._users.values())
        if not include_inactive:
            users = [u for u in users if u.is_active]
        return users

    def _create_quota(self, user_id: str, tier: str) -> UserQuota:
        """Create quota for user based on tier."""
        limits = self._tier_limits.get(tier, self._tier_limits["free"])

        # Calculate reset date (next month)
        now = datetime.now(timezone.utc)
        if now.month == 12:
            reset_at = now.replace(year=now.year + 1, month=1, day=1)
        else:
            reset_at = now.replace(month=now.month + 1, day=1)

        quota = UserQuota(
            user_id=user_id,
            tier=tier,
            monthly_requests_limit=limits["requests"],
            monthly_tokens_limit=limits["tokens"],
            storage_limit_mb=limits["storage_mb"],
            reset_at=reset_at
        )

        self._quotas[user_id] = quota
        return quota

    def get_quota(self, user_id: str) -> Optional[UserQuota]:
        """Get user quota."""
        return self._quotas.get(user_id)

    def update_quota(
        self,
        user_id: str,
        requests: int = 0,
        tokens: int = 0,
        storage_mb: float = 0
    ) -> bool:
        """Update user quota usage."""
        quota = self._quotas.get(user_id)
        if not quota:
            return False

        # Check if reset is needed
        if datetime.now(timezone.utc) > quota.reset_at:
            quota.requests_used = 0
            quota.tokens_used = 0
            quota.storage_used_mb = 0

            # Set next reset
            now = datetime.now(timezone.utc)
            if now.month == 12:
                quota.reset_at = now.replace(year=now.year + 1, month=1, day=1)
            else:
                quota.reset_at = now.replace(month=now.month + 1, day=1)

        # Update usage
        quota.requests_used += requests
        quota.tokens_used += tokens
        quota.storage_used_mb += storage_mb

        return True

    def check_quota(self, user_id: str, requests_needed: int = 1, tokens_needed: int = 0) -> tuple[bool, str]:
        """
        Check if user has quota available.

        Returns:
            Tuple of (allowed, reason)
        """
        quota = self._quotas.get(user_id)
        if not quota:
            return True, ""

        # Check requests
        if quota.monthly_requests_limit > 0:
            if quota.requests_used + requests_needed > quota.monthly_requests_limit:
                return False, f"Monthly request limit reached ({quota.monthly_requests_limit})"

        # Check tokens
        if quota.monthly_tokens_limit > 0:
            if quota.tokens_used + tokens_needed > quota.monthly_tokens_limit:
                return False, f"Monthly token limit reached ({quota.monthly_tokens_limit})"

        return True, ""

    def upgrade_tier(self, user_id: str, tier: str) -> bool:
        """Upgrade user to a new tier."""
        if tier not in self._tier_limits:
            return False

        user = self._users.get(user_id)
        if not user:
            return False

        user.metadata["tier"] = tier
        self._create_quota(user_id, tier)

        logger.info(f"Upgraded user {user_id} to tier {tier}")
        return True


# =============================================================================
# Global User Manager Instance
# =============================================================================

_user_manager: Optional[UserManager] = None


def get_user_manager() -> UserManager:
    """Get or create the global user manager."""
    global _user_manager

    if _user_manager is None:
        _user_manager = UserManager()

    return _user_manager
