# =============================================================================
# PyBotchi - Distributed Rate Limiter with Redis
# Author: Cavin Otieno
# =============================================================================

import os
import time
import logging
from typing import Optional, Tuple, Dict
from datetime import datetime, timedelta, timezone
from collections import defaultdict

import redis

logger = logging.getLogger(__name__)


# =============================================================================
# Configuration
# =============================================================================

class RateLimitConfig:
    """Configuration for rate limiting."""

    # Redis configuration
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))
    REDIS_PASSWORD: Optional[str] = os.getenv("REDIS_PASSWORD")

    # Rate limit settings
    WINDOW_SECONDS: int = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))
    MAX_REQUESTS: int = int(os.getenv("RATE_LIMIT_MAX_REQUESTS", "30"))
    MAX_REQUESTS_AUTH: int = int(os.getenv("RATE_LIMIT_MAX_REQUESTS_AUTH", "10"))
    MAX_REQUESTS_API: int = int(os.getenv("RATE_LIMIT_MAX_REQUESTS_API", "100"))

    # Connection pool settings
    REDIS_POOL_SIZE: int = 10
    REDIS_SOCKET_TIMEOUT: int = 5
    REDIS_SOCKET_CONNECT_TIMEOUT: int = 5


# =============================================================================
# Distributed Rate Limiter
# =============================================================================

class DistributedRateLimiter:
    """
    Redis-based distributed rate limiter using sliding window algorithm.
    Supports multiple rate limit configurations and IP-based tracking.
    """

    def __init__(self, config: Optional[RateLimitConfig] = None):
        self.config = config or RateLimitConfig()
        self.redis_client: Optional[redis.Redis] = None
        self._connected = False
        self._local_cache: Dict[str, list] = defaultdict(list)

    def connect(self) -> bool:
        """
        Establish connection to Redis.

        Returns:
            True if connected successfully
        """
        try:
            self.redis_client = redis.Redis(
                host=self.config.REDIS_HOST,
                port=self.config.REDIS_PORT,
                db=self.config.REDIS_DB,
                password=self.config.REDIS_PASSWORD,
                max_connections=self.config.REDIS_POOL_SIZE,
                socket_timeout=self.config.REDIS_SOCKET_TIMEOUT,
                socket_connect_timeout=self.config.REDIS_SOCKET_CONNECT_TIMEOUT,
                decode_responses=True
            )

            # Test connection
            self.redis_client.ping()
            self._connected = True
            logger.info(f"Connected to Redis at {self.config.REDIS_HOST}:{self.config.REDIS_PORT}")
            return True

        except redis.ConnectionError as e:
            logger.warning(f"Failed to connect to Redis: {e}. Falling back to local rate limiting.")
            self._connected = False
            return False
        except Exception as e:
            logger.error(f"Unexpected error connecting to Redis: {e}")
            self._connected = False
            return False

    def disconnect(self):
        """Close Redis connection."""
        if self.redis_client:
            self.redis_client.close()
            self._connected = False
            logger.info("Disconnected from Redis")

    def is_connected(self) -> bool:
        """Check if connected to Redis."""
        if not self._connected:
            return False

        try:
            self.redis_client.ping()
            return True
        except:
            self._connected = False
            return False

    def check_rate_limit(
        self,
        identifier: str,
        max_requests: Optional[int] = None,
        window_seconds: Optional[int] = None
    ) -> Tuple[bool, int, int]:
        """
        Check if request is within rate limit using sliding window.

        Args:
            identifier: Unique identifier (IP, user ID, API key, etc.)
            max_requests: Maximum requests allowed in window
            window_seconds: Time window in seconds

        Returns:
            Tuple of (allowed: bool, remaining: int, reset_time: int)
        """
        max_requests = max_requests or self.config.MAX_REQUESTS
        window_seconds = window_seconds or self.config.WINDOW_SECONDS

        if self.is_connected():
            return self._check_redis(identifier, max_requests, window_seconds)
        else:
            return self._check_local(identifier, max_requests, window_seconds)

    def _check_redis(
        self,
        identifier: str,
        max_requests: int,
        window_seconds: int
    ) -> Tuple[bool, int, int]:
        """
        Check rate limit using Redis.
        Uses sorted sets for sliding window algorithm.
        """
        key = f"ratelimit:{identifier}"
        now = time.time()
        window_start = now - window_seconds

        try:
            pipe = self.redis_client.pipeline()

            # Remove old entries outside the window
            pipe.zremrangebyscore(key, 0, window_start)

            # Count current requests in window
            pipe.zcard(key)

            # Add current request
            pipe.zadd(key, {str(now): now})

            # Set expiry on the key
            pipe.expire(key, window_seconds)

            results = pipe.execute()
            current_count = results[1]  # zcard result

            remaining = max(0, max_requests - current_count - 1)
            allowed = current_count < max_requests

            # Calculate reset time
            if allowed:
                reset_time = int(now + window_seconds)
            else:
                # Get oldest entry in window
                oldest = self.redis_client.zrange(key, 0, 0, withscores=True)
                if oldest:
                    reset_time = int(oldest[0][1] + window_seconds)
                else:
                    reset_time = int(now + window_seconds)

            return allowed, remaining, reset_time

        except redis.RedisError as e:
            logger.error(f"Redis error in rate limit check: {e}")
            # Fall back to local
            return self._check_local(identifier, max_requests, window_seconds)

    def _check_local(
        self,
        identifier: str,
        max_requests: int,
        window_seconds: int
    ) -> Tuple[bool, int, int]:
        """
        Check rate limit locally (fallback when Redis unavailable).
        Less accurate but still functional.
        """
        now = time.time()
        window_start = now - window_seconds

        # Clean old entries
        self._local_cache[identifier] = [
            t for t in self._local_cache[identifier]
            if t > window_start
        ]

        current_count = len(self._local_cache[identifier])
        remaining = max(0, max_requests - current_count - 1)
        allowed = current_count < max_requests

        if allowed:
            self._local_cache[identifier].append(now)
            reset_time = int(now + window_seconds)
        else:
            reset_time = int(self._local_cache[identifier][0] + window_seconds)

        return allowed, remaining, reset_time

    def get_usage_stats(self, identifier: str) -> Dict:
        """
        Get detailed usage statistics for an identifier.

        Returns:
            Dict with current count, window info, etc.
        """
        max_requests = self.config.MAX_REQUESTS
        window_seconds = self.config.WINDOW_SECONDS
        now = time.time()
        window_start = now - window_seconds

        if self.is_connected():
            key = f"ratelimit:{identifier}"
            try:
                # Clean and count
                self.redis_client.zremrangebyscore(key, 0, window_start)
                current_count = self.redis_client.zcard(key)

                # Get oldest entry
                oldest = self.redis_client.zrange(key, 0, 0, withscores=True)

                return {
                    "identifier": identifier,
                    "current_count": current_count,
                    "max_requests": max_requests,
                    "window_seconds": window_seconds,
                    "window_start": window_start,
                    "oldest_request": oldest[0][1] if oldest else None,
                    "percent_used": (current_count / max_requests) * 100 if max_requests > 0 else 0
                }
            except redis.RedisError as e:
                logger.error(f"Redis error getting stats: {e}")

        # Local fallback
        current_count = len([
            t for t in self._local_cache.get(identifier, [])
            if t > window_start
        ])

        return {
            "identifier": identifier,
            "current_count": current_count,
            "max_requests": max_requests,
            "window_seconds": window_seconds,
            "window_start": window_start,
            "percent_used": (current_count / max_requests) * 100 if max_requests > 0 else 0
        }

    def reset_limit(self, identifier: str) -> bool:
        """
        Reset rate limit for an identifier (admin function).

        Returns:
            True if successful
        """
        if self.is_connected():
            try:
                key = f"ratelimit:{identifier}"
                self.redis_client.delete(key)
                logger.info(f"Reset rate limit for {identifier}")
                return True
            except redis.RedisError as e:
                logger.error(f"Redis error resetting limit: {e}")
                return False

        # Local fallback
        if identifier in self._local_cache:
            self._local_cache[identifier] = []
        return True

    def cleanup_expired(self):
        """Clean up expired entries (local cache only)."""
        now = time.time()
        for identifier in list(self._local_cache.keys()):
            self._local_cache[identifier] = [
                t for t in self._local_cache[identifier]
                if t > now - self.config.WINDOW_SECONDS
            ]
            if not self._local_cache[identifier]:
                del self._local_cache[identifier]


# =============================================================================
# Rate Limit Tiers
# =============================================================================

class RateLimitTier:
    """Predefined rate limit configurations for different tiers."""

    FREE = {
        "window": 60,
        "requests": 30
    }

    STANDARD = {
        "window": 60,
        "requests": 100
    }

    PREMIUM = {
        "window": 60,
        "requests": 500
    }

    ENTERPRISE = {
        "window": 60,
        "requests": 2000
    }

    # Auth endpoints (stricter)
    AUTH = {
        "window": 60,
        "requests": 10
    }

    # File upload endpoints
    UPLOAD = {
        "window": 300,
        "requests": 20
    }


# =============================================================================
# Global Rate Limiter Instance
# =============================================================================

# Lazy initialization
_distributed_rate_limiter: Optional[DistributedRateLimiter] = None


def get_rate_limiter() -> DistributedRateLimiter:
    """Get or create the global rate limiter instance."""
    global _distributed_rate_limiter

    if _distributed_rate_limiter is None:
        _distributed_rate_limiter = DistributedRateLimiter()
        _distributed_rate_limiter.connect()

    return _distributed_rate_limiter


def init_rate_limiter(config: Optional[RateLimitConfig] = None) -> DistributedRateLimiter:
    """Initialize the global rate limiter with configuration."""
    global _distributed_rate_limiter

    _distributed_rate_limiter = DistributedRateLimiter(config)
    _distributed_rate_limiter.connect()

    return _distributed_rate_limiter


def close_rate_limiter():
    """Close the global rate limiter connection."""
    global _distributed_rate_limiter

    if _distributed_rate_limiter:
        _distributed_rate_limiter.disconnect()
        _distributed_rate_limiter = None
