"""
Unit Tests for Conversation Search

Author: Cavin Otieno
"""

import pytest
from app.search import ConversationSearch


class TestConversationSearch:
    """Test cases for ConversationSearch."""

    def setup_method(self):
        """Set up test fixtures."""
        self.search = ConversationSearch()

    @pytest.fixture
    def indexed_messages(self):
        """Fixture providing indexed messages."""
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "I need help with Python programming."},
            {"role": "assistant", "content": "Python is a great language for beginners."}
        ]
        self.search.index_session("session1", messages)
        return messages

    def test_index_session(self, indexed_messages):
        """Test indexing a session."""
        assert len(self.search._sessions) == 1
        assert "session1" in self.search._sessions

    def test_search_finds_match(self, indexed_messages):
        """Test that search finds matching messages."""
        results = self.search.search("Python")

        assert len(results) > 0
        assert any("Python" in r.matched_text for r in results)

    def test_search_case_insensitive(self, indexed_messages):
        """Test that search is case insensitive."""
        results_lower = self.search.search("python")
        results_upper = self.search.search("PYTHON")

        assert len(results_lower) > 0
        assert len(results_upper) > 0

    def test_search_no_match(self, indexed_messages):
        """Test search with no matches."""
        results = self.search.search("javascript")

        assert len(results) == 0

    def test_search_session_filter(self, indexed_messages):
        """Test searching within a specific session."""
        # Index another session
        self.search.index_session("session2", [
            {"role": "user", "content": "Tell me about JavaScript."},
            {"role": "assistant", "content": "JavaScript is for web development."}
        ])

        # Search all sessions
        all_results = self.search.search("JavaScript")

        # Search specific session
        session_results = self.search.search("JavaScript", session_id="session1")

        assert len(all_results) > len(session_results)

    def test_search_relevance_scoring(self, indexed_messages):
        """Test that results are ranked by relevance."""
        results = self.search.search("Python")

        if len(results) > 1:
            # First result should have higher score
            assert results[0].relevance_score >= results[1].relevance_score

    def test_search_context_extraction(self, indexed_messages):
        """Test that context is extracted correctly."""
        results = self.search.search("Python")

        if results:
            # Should have some context
            assert len(results[0].matched_text) > 0

    def test_remove_session(self, indexed_messages):
        """Test removing a session from index."""
        result = self.search.remove_session("session1")

        assert result is True
        assert "session1" not in self.search._sessions

    def test_remove_nonexistent_session(self):
        """Test removing a session that doesn't exist."""
        result = self.search.remove_session("nonexistent")

        assert result is False

    def test_get_indexed_sessions(self, indexed_messages):
        """Test getting list of indexed sessions."""
        sessions = self.search.get_indexed_sessions()

        assert "session1" in sessions

    def test_get_stats(self, indexed_messages):
        """Test getting search index statistics."""
        stats = self.search.get_stats()

        assert stats["indexed_sessions"] == 1
        assert stats["total_messages"] == 3
        assert stats["indexed_words"] > 0

    def test_search_empty_query(self):
        """Test search with empty query."""
        results = self.search.search("")

        assert len(results) == 0

    def test_search_max_results(self, indexed_messages):
        """Test limiting search results."""
        results = self.search.search("Python", max_results=1)

        assert len(results) <= 1
