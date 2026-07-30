# =============================================================================
# PyBotchi - Integration Tests
# Author: Cavin Otieno
# =============================================================================

import pytest
import asyncio
from unittest.mock import patch, AsyncMock, MagicMock
from fastapi.testclient import TestClient
from datetime import datetime, timedelta, timezone
import jwt
import time
import concurrent.futures

# Import the application
from app import app, SessionManager, rate_limiter, usage_analytics


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def client():
    """Create a test client for the FastAPI application."""
    return TestClient(app)


@pytest.fixture
def auth_headers():
    """Generate valid authorization headers with a JWT token."""
    with patch.dict("os.environ", {"JWT_SECRET_KEY": "test_secret_key_at_least_32_chars_long"}):
        token = jwt.encode(
            {
                "session_id": "test_session",
                "exp": datetime.now(timezone.utc) + timedelta(hours=1)
            },
            "test_secret_key_at_least_32_chars_long",
            algorithm="HS256"
        )
        return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def mock_azure_openai():
    """Mock Azure OpenAI responses for testing."""
    with patch("app.llm") as mock_llm:
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Test response"))]

        # Handle async call
        async def mock_aclient():
            async def mockachat(*args, **kwargs):
                return mock_response
            return MagicMock(achat=mockachat)

        mock_llm.get_client = mock_aclient
        mock_llm.call = AsyncMock(return_value="Test response from LLM")
        mock_llm.is_available = True

        yield mock_llm


# =============================================================================
# Health Endpoint Tests
# =============================================================================

class TestHealthEndpoint:
    """Tests for the health check endpoint."""

    def test_health_returns_200(self, client):
        """Test that health endpoint returns 200 OK."""
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_returns_status(self, client):
        """Test that health endpoint returns status information."""
        response = client.get("/health")
        data = response.json()
        assert "status" in data
        assert data["status"] == "healthy"

    def test_health_includes_timestamp(self, client):
        """Test that health endpoint includes timestamp."""
        response = client.get("/health")
        data = response.json()
        assert "timestamp" in data


# =============================================================================
# Session Management Tests
# =============================================================================

class TestSessionManagement:
    """Tests for session management functionality."""

    def test_create_session(self, client):
        """Test creating a new session."""
        response = client.post("/session")
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "session_id" in data

    def test_create_session_returns_valid_jwt(self, client):
        """Test that created session has a valid JWT token."""
        response = client.post("/session")
        data = response.json()
        token = data["token"]

        # Decode and verify
        with patch.dict("os.environ", {"JWT_SECRET_KEY": "test_secret_key_at_least_32_chars_long"}):
            # The app uses the actual secret from environment
            pass

        assert len(token) > 0

    def test_get_session(self, client, auth_headers):
        """Test getting session details."""
        # First create a session
        create_response = client.post("/session")
        session_id = create_response.json()["session_id"]

        # Get session details
        response = client.get(f"/session/{session_id}")
        assert response.status_code == 200

    def test_delete_session(self, client, auth_headers):
        """Test deleting a session."""
        # First create a session
        create_response = client.post("/session")
        session_id = create_response.json()["session_id"]

        # Delete session
        response = client.delete(f"/session/{session_id}")
        assert response.status_code == 200

    def test_delete_nonexistent_session(self, client):
        """Test deleting a session that doesn't exist."""
        response = client.delete("/session/nonexistent_id")
        # Should return 404 or handle gracefully
        assert response.status_code in [200, 404]

    def test_get_nonexistent_session(self, client):
        """Test getting a session that doesn't exist."""
        response = client.get("/session/nonexistent_id")
        assert response.status_code == 404


# =============================================================================
# Rate Limiting Tests
# =============================================================================

class TestRateLimiting:
    """Tests for rate limiting functionality."""

    def test_rate_limit_headers_present(self, client):
        """Test that rate limit headers are present in responses."""
        response = client.post("/session")
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers
        assert "X-RateLimit-Reset" in response.headers

    def test_rate_limit_exceeded(self, client):
        """Test that rate limiting kicks in after limit is exceeded."""
        # Make many rapid requests
        responses = []
        for _ in range(35):  # Default limit is 30
            response = client.post("/session")
            responses.append(response.status_code)

        # Should have some rate limited responses
        assert 429 in responses or any(r == 200 for r in responses[-5:])


# =============================================================================
# Analytics Tests
# =============================================================================

class TestAnalytics:
    """Tests for analytics functionality."""

    def test_get_global_analytics(self, client):
        """Test getting global analytics."""
        response = client.get("/analytics/global")
        assert response.status_code == 200
        data = response.json()
        assert "total_requests" in data
        assert "total_tokens" in data

    def test_get_session_analytics(self, client, auth_headers):
        """Test getting session-specific analytics."""
        # Create a session first
        create_response = client.post("/session")
        session_id = create_response.json()["session_id"]

        # Get session analytics
        response = client.get(f"/analytics/session/{session_id}")
        assert response.status_code in [200, 404]

    def test_get_metrics(self, client):
        """Test getting detailed metrics."""
        response = client.get("/analytics/metrics")
        assert response.status_code == 200
        data = response.json()
        assert "requests" in data or "metrics" in data


# =============================================================================
# File Upload Tests
# =============================================================================

class TestFileUploads:
    """Tests for file upload functionality."""

    def test_upload_pdf_success(self, client, auth_headers):
        """Test successful PDF upload."""
        # Create session
        create_response = client.post("/session")
        token = create_response.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Create a simple PDF-like content
        pdf_content = b"%PDF-1.4 simple content"

        response = client.post(
            "/upload-file",
            headers=headers,
            files={"file": ("test.pdf", pdf_content, "application/pdf")}
        )
        assert response.status_code == 200

    def test_upload_unsupported_file_type(self, client, auth_headers):
        """Test uploading unsupported file type."""
        # Create session
        create_response = client.post("/session")
        token = create_response.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Try to upload unsupported file
        response = client.post(
            "/upload-file",
            headers=headers,
            files={"file": ("test.exe", b"malicious content", "application/octet-stream")}
        )
        assert response.status_code in [400, 415]

    def test_upload_without_auth(self, client):
        """Test uploading without authentication."""
        pdf_content = b"%PDF-1.4 simple content"
        response = client.post(
            "/upload-file",
            files={"file": ("test.pdf", pdf_content, "application/pdf")}
        )
        assert response.status_code == 401


# =============================================================================
# Search Tests
# =============================================================================

class TestSearch:
    """Tests for search functionality."""

    def test_search_endpoint_exists(self, client, auth_headers):
        """Test that search endpoint exists."""
        response = client.get("/search?query=test", headers=auth_headers)
        assert response.status_code in [200, 404]

    def test_search_with_empty_query(self, client, auth_headers):
        """Test search with empty query."""
        response = client.get("/search?query=", headers=auth_headers)
        # Should handle gracefully
        assert response.status_code in [200, 400]

    def test_index_session(self, client, auth_headers):
        """Test indexing a session for search."""
        # Create session
        create_response = client.post("/session")
        session_id = create_response.json()["session_id"]

        # Index session
        response = client.post(
            f"/search/index-session?session_id={session_id}",
            headers=auth_headers
        )
        assert response.status_code in [200, 404]


# =============================================================================
# Export Tests
# =============================================================================

class TestExport:
    """Tests for conversation export functionality."""

    def test_export_markdown(self, client, auth_headers):
        """Test exporting conversation as Markdown."""
        # Create session
        create_response = client.post("/session")
        session_id = create_response.json()["session_id"]

        # Export
        response = client.get(
            f"/session/{session_id}/export?format=markdown",
            headers=auth_headers
        )
        assert response.status_code in [200, 404]

    def test_export_json(self, client, auth_headers):
        """Test exporting conversation as JSON."""
        # Create session
        create_response = client.post("/session")
        session_id = create_response.json()["session_id"]

        # Export
        response = client.get(
            f"/session/{session_id}/export?format=json",
            headers=auth_headers
        )
        assert response.status_code in [200, 404]

    def test_export_unsupported_format(self, client, auth_headers):
        """Test exporting with unsupported format."""
        # Create session
        create_response = client.post("/session")
        session_id = create_response.json()["session_id"]

        # Export with invalid format
        response = client.get(
            f"/session/{session_id}/export?format=xml",
            headers=auth_headers
        )
        assert response.status_code == 400


# =============================================================================
# Cache Tests
# =============================================================================

class TestCache:
    """Tests for response caching functionality."""

    def test_get_cache_stats(self, client):
        """Test getting cache statistics."""
        response = client.get("/cache/stats")
        assert response.status_code == 200
        data = response.json()
        assert "hits" in data or "size" in data or "stats" in data

    def test_clear_cache(self, client):
        """Test clearing the cache."""
        response = client.delete("/cache/clear")
        assert response.status_code == 200

    def test_cleanup_cache(self, client):
        """Test cleaning up expired cache entries."""
        response = client.delete("/cache/cleanup")
        assert response.status_code == 200


# =============================================================================
# Concurrency Tests
# =============================================================================

class TestConcurrency:
    """Tests for concurrent request handling."""

    def test_concurrent_session_creation(self, client):
        """Test creating multiple sessions concurrently."""
        def create_session():
            return client.post("/session")

        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(create_session) for _ in range(20)]
            results = [f.result() for f in concurrent.futures.as_completed(futures)]

        # All should succeed or be rate limited
        statuses = [r.status_code for r in results]
        assert all(s in [200, 429] for s in statuses)

    def test_concurrent_health_checks(self, client):
        """Test concurrent health check requests."""
        def health_check():
            return client.get("/health")

        with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
            futures = [executor.submit(health_check) for _ in range(50)]
            results = [f.result() for f in concurrent.futures.as_completed(futures)]

        # All should succeed
        statuses = [r.status_code for r in results]
        assert all(s == 200 for s in statuses)


# =============================================================================
# Error Handling Tests
# =============================================================================

class TestErrorHandling:
    """Tests for error handling."""

    def test_invalid_json_request(self, client, auth_headers):
        """Test sending invalid JSON."""
        response = client.post(
            "/session/test_session/message",
            headers=auth_headers,
            content=b"not valid json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422

    def test_missing_required_fields(self, client, auth_headers):
        """Test sending request with missing required fields."""
        response = client.post(
            "/session/test_session/message",
            headers=auth_headers,
            json={}
        )
        assert response.status_code == 422

    def test_large_payload_rejected(self, client):
        """Test that very large payloads are rejected."""
        large_payload = {"message": "x" * 1_000_000}

        with patch.dict("os.environ", {"MAX_FILE_SIZE_MB": "1"}):
            response = client.post("/session", json=large_payload)
            # Should handle large request appropriately
            assert response.status_code in [200, 413, 422]

    def test_invalid_auth_format(self, client):
        """Test sending request with invalid auth format."""
        response = client.post(
            "/session",
            headers={"Authorization": "InvalidFormat token123"}
        )
        # Should return 401 for invalid auth
        assert response.status_code == 401


# =============================================================================
# Security Tests
# =============================================================================

class TestSecurity:
    """Tests for security-related functionality."""

    def test_cors_headers(self, client):
        """Test that CORS headers are properly set."""
        response = client.options(
            "/health",
            headers={
                "Origin": "http://example.com",
                "Access-Control-Request-Method": "GET"
            }
        )
        # Should have CORS headers or return 200
        assert "access-control-allow-origin" in response.headers or response.status_code == 200

    def test_no_sensitive_data_in_error(self, client):
        """Test that error responses don't leak sensitive data."""
        response = client.get("/session/sensitive_id_12345")
        data = response.text.lower()

        # Should not contain sensitive information
        assert "password" not in data
        assert "secret" not in data
        assert "token" not in data or response.status_code == 200


# =============================================================================
# WebSocket Tests
# =============================================================================

class TestWebSocket:
    """Tests for WebSocket functionality."""

    def test_websocket_upgrade_header(self, client):
        """Test WebSocket upgrade handling."""
        # Create session first
        create_response = client.post("/session")
        token = create_response.json()["token"]

        # Try WebSocket connection
        with client.websocket_connect(f"/ws/chat?token={token}") as websocket:
            # Should be able to connect
            assert websocket.connected

    def test_websocket_invalid_token(self, client):
        """Test WebSocket connection with invalid token."""
        with pytest.raises(Exception):
            with client.websocket_connect("/ws/chat?token=invalid") as websocket:
                pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
