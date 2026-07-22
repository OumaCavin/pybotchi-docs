"""
Unit Tests for Rate Limiting

Author: Cavin Otieno
"""

import pytest
import time
from app import RateLimiter


class TestRateLimiter:
    """Test cases for RateLimiter."""

    def setup_method(self):
        """Set up test fixtures."""
        self.limiter = RateLimiter(window_seconds=1, max_requests=5)

    def test_allows_requests_within_limit(self):
        """Test that requests within limit are allowed."""
        for i in range(5):
            allowed, remaining = self.limiter.is_allowed("test_client")
            assert allowed is True
            assert remaining == 4 - i

    def test_blocks_requests_over_limit(self):
        """Test that requests over limit are blocked."""
        # Use up all requests
        for _ in range(5):
            self.limiter.is_allowed("test_client")

        # Next request should be blocked
        allowed, remaining = self.limiter.is_allowed("test_client")

        assert allowed is False
        assert remaining == 0

    def test_different_clients_have_separate_limits(self):
        """Test that different clients have separate rate limits."""
        # Use up client1's limit
        for _ in range(5):
            self.limiter.is_allowed("client1")

        # Client2 should still be allowed
        allowed, remaining = self.limiter.is_allowed("client2")

        assert allowed is True
        assert remaining == 4

    def test_window_cleanup(self):
        """Test that old requests are cleaned up after window expires."""
        # Use some requests
        for _ in range(3):
            self.limiter.is_allowed("test_client")

        # Wait for window to expire
        time.sleep(1.1)

        # Should be reset
        allowed, remaining = self.limiter.is_allowed("test_client")

        assert allowed is True
        assert remaining == 4

    def test_retry_after_calculation(self):
        """Test retry_after calculation."""
        # Use up all requests
        for _ in range(5):
            self.limiter.is_allowed("test_client")

        retry_after = self.limiter.get_retry_after("test_client")

        assert retry_after > 0
        assert retry_after <= 1

    def test_retry_after_for_new_client(self):
        """Test retry_after for a client with no requests."""
        retry_after = self.limiter.get_retry_after("new_client")

        assert retry_after == 0
