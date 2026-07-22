"""
Unit Tests for Session Management

Author: Cavin Otieno
"""

import pytest
from datetime import datetime, timedelta, timezone
from app import SessionManager


class TestSessionManager:
    """Test cases for SessionManager."""

    def setup_method(self):
        """Set up test fixtures."""
        self.manager = SessionManager(expiry_hours=24)

    def test_create_session(self):
        """Test creating a new session."""
        session_id = "test-session-1"
        session = self.manager.get_session(session_id)

        assert session is not None
        assert "ctx" in session
        assert "created_at" in session
        assert "last_accessed" in session
        assert session_id in self.manager._store

    def test_get_existing_session(self):
        """Test retrieving an existing session."""
        session_id = "test-session-2"
        self.manager.get_session(session_id)

        # Get the same session again
        session = self.manager.get_session(session_id)

        assert session is not None
        assert session_id in self.manager._store

    def test_delete_session(self):
        """Test deleting a session."""
        session_id = "test-session-3"
        self.manager.get_session(session_id)

        # Delete the session
        result = self.manager.delete_session(session_id)

        assert result is True
        assert session_id not in self.manager._store

    def test_delete_nonexistent_session(self):
        """Test deleting a session that doesn't exist."""
        result = self.manager.delete_session("nonexistent-session")

        assert result is False

    def test_cleanup_expired_sessions(self):
        """Test cleanup of expired sessions."""
        session_id = "old-session"

        # Create an old session manually
        old_time = datetime.now(timezone.utc) - timedelta(hours=48)
        self.manager._store[session_id] = {
            "ctx": None,
            "created_at": old_time,
            "last_accessed": old_time,
            "token_count": 0
        }

        # Cleanup
        cleaned = self.manager.cleanup_expired_sessions()

        assert cleaned == 1
        assert session_id not in self.manager._store

    def test_session_count(self):
        """Test session count property."""
        self.manager.get_session("s1")
        self.manager.get_session("s2")
        self.manager.get_session("s3")

        assert self.manager.session_count == 3

    def test_session_updates_last_accessed(self):
        """Test that getting a session updates last_accessed."""
        session_id = "test-session-4"
        initial_session = self.manager.get_session(session_id)
        initial_time = initial_session["last_accessed"]

        # Wait a tiny bit and get again
        import time
        time.sleep(0.01)

        updated_session = self.manager.get_session(session_id)

        assert updated_session["last_accessed"] >= initial_time
