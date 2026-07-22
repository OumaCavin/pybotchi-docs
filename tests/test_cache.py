"""
Unit Tests for Response Cache

Author: Cavin Otieno
"""

import pytest
import time
from app.cache import ResponseCache


class TestResponseCache:
    """Test cases for ResponseCache."""

    def setup_method(self):
        """Set up test fixtures."""
        self.cache = ResponseCache(max_size=10, default_ttl_seconds=1)

    @pytest.fixture
    def sample_messages(self):
        """Fixture providing sample messages."""
        return [{"role": "user", "content": "Hello"}]

    def test_cache_set_and_get(self, sample_messages):
        """Test setting and getting a cache entry."""
        self.cache.set(sample_messages, "Hello, how can I help?")

        result = self.cache.get(sample_messages)

        assert result == "Hello, how can I help?"

    def test_cache_miss(self, sample_messages):
        """Test cache miss returns None."""
        result = self.cache.get(sample_messages)

        assert result is None

    def test_cache_invalidate(self, sample_messages):
        """Test invalidating a cache entry."""
        self.cache.set(sample_messages, "Response")
        self.cache.invalidate(sample_messages)

        result = self.cache.get(sample_messages)

        assert result is None

    def test_cache_clear(self, sample_messages):
        """Test clearing all cache entries."""
        self.cache.set(sample_messages, "Response")
        self.cache.set([{"role": "user", "content": "Another"}], "Another response")

        cleared = self.cache.clear()

        assert cleared == 2
        assert len(self.cache._cache) == 0

    def test_cache_lru_eviction(self):
        """Test LRU eviction when cache is full."""
        cache = ResponseCache(max_size=2, default_ttl_seconds=60)

        cache.set([{"role": "user", "content": "msg1"}], "Response 1")
        cache.set([{"role": "user", "content": "msg2"}], "Response 2")
        cache.set([{"role": "user", "content": "msg3"}], "Response 3")

        # First message should be evicted
        assert cache.get([{"role": "user", "content": "msg1"}]) is None
        assert cache.get([{"role": "user", "content": "msg2"}]) is not None
        assert cache.get([{"role": "user", "content": "msg3"}]) is not None

    def test_cache_ttl_expiration(self, sample_messages):
        """Test that entries expire after TTL."""
        self.cache.set(sample_messages, "Response")

        # Should be available immediately
        assert self.cache.get(sample_messages) is not None

        # Wait for TTL to expire
        time.sleep(1.1)

        # Should be expired
        assert self.cache.get(sample_messages) is None

    def test_cache_cleanup_expired(self, sample_messages):
        """Test cleanup of expired entries."""
        self.cache.set(sample_messages, "Response")

        time.sleep(1.1)

        removed = self.cache.cleanup_expired()

        assert removed >= 1

    def test_cache_stats(self, sample_messages):
        """Test cache statistics."""
        self.cache.set(sample_messages, "Response")

        # First access is a miss (before set)
        self.cache.get([{"role": "other", "content": "other"}])

        # Second access should hit
        self.cache.get(sample_messages)

        stats = self.cache.get_stats()

        assert stats["entries"] == 1
        assert stats["max_size"] == 10
        assert stats["hits"] >= 1
        assert stats["misses"] >= 1

    def test_cache_hits_miss_tracking(self, sample_messages):
        """Test that hits and misses are tracked correctly."""
        # Miss
        self.cache.get(sample_messages)

        # Set and hit
        self.cache.set(sample_messages, "Response")
        self.cache.get(sample_messages)

        stats = self.cache.get_stats()

        assert stats["misses"] >= 1
        assert stats["hits"] >= 1

    def test_get_entries(self, sample_messages):
        """Test getting recent cache entries."""
        self.cache.set(sample_messages, "Response 1")
        self.cache.set([{"role": "user", "content": "msg2"}], "Response 2")

        entries = self.cache.get_entries(limit=10)

        assert len(entries) == 2
        assert all("key_prefix" in e for e in entries)

    def test_different_messages_different_keys(self):
        """Test that different messages get different cache keys."""
        msg1 = [{"role": "user", "content": "Hello"}]
        msg2 = [{"role": "user", "content": "Hi"}]

        self.cache.set(msg1, "Response 1")
        self.cache.set(msg2, "Response 2")

        assert self.cache.get(msg1) == "Response 1"
        assert self.cache.get(msg2) == "Response 2"
