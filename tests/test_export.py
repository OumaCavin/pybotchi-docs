"""
Unit Tests for Conversation Export

Author: Cavin Otieno
"""

import pytest
from app.export import ConversationExporter


class TestConversationExporter:
    """Test cases for ConversationExporter."""

    @pytest.fixture
    def sample_messages(self):
        """Fixture providing sample messages."""
        return [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Hello, how are you?"},
            {"role": "assistant", "content": "I am doing great!"}
        ]

    def test_export_markdown(self, sample_messages):
        """Test Markdown export."""
        result = ConversationExporter.export_markdown(
            messages=sample_messages,
            session_id="test-session"
        )

        assert "# Conversation Export" in result
        assert "test-session" in result
        assert "You are a helpful assistant" in result
        assert "Hello, how are you?" in result
        assert "I am doing great!" in result

    def test_export_json(self, sample_messages):
        """Test JSON export."""
        import json

        result = ConversationExporter.export_json(
            messages=sample_messages,
            session_id="test-session"
        )

        data = json.loads(result)

        assert data["session_id"] == "test-session"
        assert data["message_count"] == 3
        assert len(data["messages"]) == 3

    def test_export_plain_text(self, sample_messages):
        """Test plain text export."""
        result = ConversationExporter.export_plain_text(
            messages=sample_messages,
            session_id="test-session"
        )

        assert "CONVERSATION EXPORT" in result
        assert "SYSTEM" in result
        assert "USER" in result
        assert "ASSISTANT" in result
        assert "Hello, how are you?" in result

    def test_export_html(self, sample_messages):
        """Test HTML export."""
        result = ConversationExporter.export_html(
            messages=sample_messages,
            session_id="test-session"
        )

        assert "<!DOCTYPE html>" in result
        assert "test-session" in result
        assert "message-user" in result
        assert "message-assistant" in result

    def test_export_unsupported_format(self, sample_messages):
        """Test that unsupported formats raise ValueError."""
        with pytest.raises(ValueError) as exc_info:
            ConversationExporter.export(
                messages=sample_messages,
                session_id="test-session",
                format="unsupported"
            )

        assert "Unsupported export format" in str(exc_info.value)

    def test_export_format_aliases(self, sample_messages):
        """Test format name aliases."""
        # Test 'md' is same as 'markdown'
        md_result = ConversationExporter.export(sample_messages, "s1", "md")
        markdown_result = ConversationExporter.export(sample_messages, "s1", "markdown")

        assert md_result == markdown_result

        # Test 'txt' is same as 'text'
        txt_result = ConversationExporter.export(sample_messages, "s1", "txt")
        text_result = ConversationExporter.export(sample_messages, "s1", "text")

        assert txt_result == text_result

    def test_empty_messages(self):
        """Test export with empty messages."""
        result_md = ConversationExporter.export_markdown([], "test")
        result_json = ConversationExporter.export_json([], "test")

        assert "Conversation Export" in result_md
        assert '"messages": []' in result_json
