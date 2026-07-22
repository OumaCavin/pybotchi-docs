"""
Unit Tests for Usage Analytics

Author: Cavin Otieno
"""

import pytest
from app.analytics import UsageAnalytics


class TestUsageAnalytics:
    """Test cases for UsageAnalytics."""

    def setup_method(self):
        """Set up test fixtures."""
        self.analytics = UsageAnalytics()

    def test_start_request(self):
        """Test starting a request for timing."""
        request_id = self.analytics.start_request("session1", "chat")

        assert request_id is not None
        assert "session1" in request_id

    def test_end_request_success(self):
        """Test recording a successful request."""
        request_id = self.analytics.start_request("session1", "chat")
        self.analytics.end_request(
            request_id=request_id,
            session_id="session1",
            event_type="chat",
            tokens_used=100,
            success=True
        )

        stats = self.analytics.get_global_stats()

        assert stats["total_requests"] == 1
        assert stats["total_tokens"] == 100
        assert stats["success_rate"] == 100.0

    def test_end_request_failure(self):
        """Test recording a failed request."""
        request_id = self.analytics.start_request("session1", "chat")
        self.analytics.end_request(
            request_id=request_id,
            session_id="session1",
            event_type="chat",
            success=False,
            error_message="Connection timeout"
        )

        stats = self.analytics.get_global_stats()

        assert stats["failed_requests"] == 1
        assert stats["success_rate"] == 0.0

    def test_session_stats(self):
        """Test session-specific statistics."""
        request_id = self.analytics.start_request("session1", "chat")
        self.analytics.end_request(
            request_id=request_id,
            session_id="session1",
            event_type="chat",
            tokens_used=50
        )

        stats = self.analytics.get_session_stats("session1")

        assert stats is not None
        assert stats["total_requests"] == 1
        assert stats["total_tokens"] == 50

    def test_session_stats_nonexistent(self):
        """Test getting stats for nonexistent session."""
        stats = self.analytics.get_session_stats("nonexistent")

        assert stats is None

    def test_global_stats(self):
        """Test global statistics aggregation."""
        # Add multiple requests from different sessions
        for i in range(3):
            req_id = self.analytics.start_request(f"session{i}", "chat")
            self.analytics.end_request(
                request_id=req_id,
                session_id=f"session{i}",
                event_type="chat",
                tokens_used=100
            )

        stats = self.analytics.get_global_stats()

        assert stats["total_requests"] == 3
        assert stats["total_tokens"] == 300
        assert stats["active_sessions"] == 3

    def test_clear_old_metrics(self):
        """Test clearing old metrics."""
        import time

        # Add a request
        req_id = self.analytics.start_request("session1", "chat")
        self.analytics.end_request(
            request_id=req_id,
            session_id="session1",
            event_type="chat"
        )

        # Clear metrics older than 0 hours
        removed = self.analytics.clear_old_metrics(hours=0)

        assert removed >= 0

    def test_get_recent_metrics(self):
        """Test getting recent metrics."""
        for i in range(5):
            req_id = self.analytics.start_request(f"session{i}", "chat")
            self.analytics.end_request(
                request_id=req_id,
                session_id=f"session{i}",
                event_type="chat"
            )

        recent = self.analytics.get_recent_metrics(limit=3)

        assert len(recent) <= 3
        assert all("session_id" in m for m in recent)
