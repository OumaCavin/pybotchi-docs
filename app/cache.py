"""
Response Caching Module

Provides caching for LLM responses to reduce API calls and improve response times.

Author: Cavin Otieno
Email: cavin.otieno012@gmail.com
"""

import hashlib
import time
from typing import Optional, Dict, Any
from dataclasses import dataclass
import threading
import re


@dataclass
class CacheEntry:
    """Represents a cached response."""
    key: str
    response: str
    created_at: float
    last_accessed: float
    access_count: int
    metadata: Dict[str, Any]


class ResponseCache:
    """
    LLM response cache with TTL and LRU eviction.

    Features:
    - Time-based expiration (TTL)
    - LRU (Least Recently Used) eviction when cache is full
    - Configurable cache size
    - Hit/miss statistics
    - Thread-safe operations
    """

    def __init__(
        self,
        max_size: int = 1000,
        default_ttl_seconds: int = 3600,
        enable_fuzzy_match: bool = False
    ):
        """
        Initialize the response cache.

        Args:
            max_size: Maximum number of entries to cache
            default_ttl_seconds: Default time-to-live for cache entries
            enable_fuzzy_match: Enable approximate matching (experimental)
        """
        self._cache: Dict[str, CacheEntry] = {}
        self._max_size = max_size
        self._default_ttl = default_ttl_seconds
        self._enable_fuzzy = enable_fuzzy_match
        self._lock = threading.Lock()

        # Statistics
        self._hits = 0
        self._misses = 0
        self._evictions = 0

    def _generate_key(
        self,
        messages: list,
        system_prompt: Optional[str] = None
    ) -> str:
        """
        Generate a cache key from messages.

        Args:
            messages: List of message dictionaries
            system_prompt: Optional system prompt

        Returns:
            SHA256 hash key
        """
        # Normalize messages for consistent hashing
        normalized = []

        for msg in messages:
            role = msg.get("role", "")
            content = msg.get("content", "")
            normalized.append(f"{role}:{content}")

        if system_prompt:
            normalized.insert(0, f"system:{system_prompt}")

        # Create deterministic string
        combined = "|".join(normalized)

        # Generate hash
        return hashlib.sha256(combined.encode()).hexdigest()

    def _normalize_text(self, text: str) -> str:
        """Normalize text for fuzzy matching."""
        # Lowercase, remove extra whitespace, remove punctuation
        text = text.lower()
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'[^\w\s]', '', text)
        return text.strip()

    def _fuzzy_match(
        self,
        query_normalized: str,
        cache_key: str,
        cache_response: str
    ) -> bool:
        """
        Check if query fuzzy-matches a cached response.

        This is an experimental feature for handling slight variations
        in user queries.
        """
        if not self._enable_fuzzy:
            return False

        response_normalized = self._normalize_text(cache_response)

        # Simple overlap check
        query_words = set(query_normalized.split())
        response_words = set(response_normalized.split())

        if not query_words:
            return False

        overlap = len(query_words & response_words) / len(query_words)
        return overlap >= 0.8  # 80% word overlap threshold

    def get(
        self,
        messages: list,
        system_prompt: Optional[str] = None
    ) -> Optional[str]:
        """
        Get a cached response for the given messages.

        Args:
            messages: List of message dictionaries
            system_prompt: Optional system prompt

        Returns:
            Cached response string or None if not found/expired
        """
        key = self._generate_key(messages, system_prompt)

        with self._lock:
            if key not in self._cache:
                self._misses += 1
                return None

            entry = self._cache[key]
            current_time = time.time()

            # Check expiration
            if current_time - entry.created_at > self._default_ttl:
                del self._cache[key]
                self._misses += 1
                return None

            # Update access metadata
            entry.last_accessed = current_time
            entry.access_count += 1
            self._hits += 1

            return entry.response

    def set(
        self,
        messages: list,
        response: str,
        system_prompt: Optional[str] = None,
        ttl_seconds: Optional[int] = None
    ) -> None:
        """
        Cache a response.

        Args:
            messages: List of message dictionaries
            response: The response to cache
            system_prompt: Optional system prompt
            ttl_seconds: Optional custom TTL (uses default if not specified)
        """
        key = self._generate_key(messages, system_prompt)
        current_time = time.time()

        with self._lock:
            # Evict if at capacity (LRU)
            if key not in self._cache and len(self._cache) >= self._max_size:
                self._evict_lru()

            self._cache[key] = CacheEntry(
                key=key,
                response=response,
                created_at=current_time,
                last_accessed=current_time,
                access_count=1,
                metadata={"ttl": ttl_seconds or self._default_ttl}
            )

    def _evict_lru(self) -> Optional[str]:
        """Evict the least recently used entry."""
        if not self._cache:
            return None

        # Find entry with oldest last_accessed
        lru_key = min(
            self._cache.keys(),
            key=lambda k: self._cache[k].last_accessed
        )

        del self._cache[lru_key]
        self._evictions += 1

        return lru_key

    def invalidate(self, messages: list, system_prompt: Optional[str] = None) -> bool:
        """
        Invalidate a specific cache entry.

        Args:
            messages: List of message dictionaries
            system_prompt: Optional system prompt

        Returns:
            True if entry was found and invalidated
        """
        key = self._generate_key(messages, system_prompt)

        with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False

    def clear(self) -> int:
        """
        Clear all cache entries.

        Returns:
            Number of entries cleared
        """
        with self._lock:
            count = len(self._cache)
            self._cache.clear()
            return count

    def cleanup_expired(self) -> int:
        """
        Remove all expired entries.

        Returns:
            Number of entries removed
        """
        current_time = time.time()
        removed = 0

        with self._lock:
            expired_keys = [
                key for key, entry in self._cache.items()
                if current_time - entry.created_at > entry.metadata.get("ttl", self._default_ttl)
            ]

            for key in expired_keys:
                del self._cache[key]
                removed += 1

        return removed

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self._lock:
            total_requests = self._hits + self._misses
            hit_rate = (self._hits / total_requests * 100) if total_requests > 0 else 0

            return {
                "entries": len(self._cache),
                "max_size": self._max_size,
                "hits": self._hits,
                "misses": self._misses,
                "evictions": self._evictions,
                "hit_rate_percent": round(hit_rate, 2),
                "fuzzy_matching_enabled": self._enable_fuzzy,
                "default_ttl_seconds": self._default_ttl
            }

    def get_entries(self, limit: int = 10) -> list:
        """
        Get recent cache entries for debugging.

        Args:
            limit: Maximum number of entries to return

        Returns:
            List of entry summaries
        """
        with self._lock:
            entries = sorted(
                self._cache.values(),
                key=lambda e: e.last_accessed,
                reverse=True
            )[:limit]

            return [
                {
                    "key_prefix": entry.key[:16] + "...",
                    "created_at": entry.created_at,
                    "access_count": entry.access_count,
                    "response_preview": entry.response[:100] + "..."
                }
                for entry in entries
            ]


# Global cache instance
response_cache = ResponseCache(max_size=500, default_ttl_seconds=1800)
