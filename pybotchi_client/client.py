# =============================================================================
# PyBotchi Client - Main Client Class
# Author: Cavin Otieno
# =============================================================================

"""
Main PyBotchi client implementation.
Provides a high-level interface for all PyBotchi API features.
"""

import os
import json
import time
from typing import Optional, Dict, List, Any, Iterator
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .exceptions import (
    PyBotchiError,
    AuthenticationError,
    RateLimitError,
    APIError,
    FileUploadError,
    SessionError
)


class PyBotchiClient:
    """
    Python client for PyBotchi API.

    Provides easy-to-use methods for:
    - Authentication and session management
    - Chat interactions
    - File uploads
    - Analytics and monitoring
    - Search and export

    Usage:
        client = PyBotchiClient("http://localhost:8000")
        client.login()
        response = client.chat("Hello!")
    """

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        token: str = None,
        timeout: int = 30,
        max_retries: int = 3
    ):
        """
        Initialize the PyBotchi client.

        Args:
            base_url: Base URL of the PyBotchi API
            token: Optional JWT token for authentication
            timeout: Request timeout in seconds
            max_retries: Maximum number of retries for failed requests
        """
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout

        # Setup session with retry logic
        self.session = requests.Session()
        retry_strategy = Retry(
            total=max_retries,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504]
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    # =========================================================================
    # Authentication
    # =========================================================================

    def login(self) -> Dict[str, Any]:
        """
        Login and create a new session.

        Returns:
            Dict containing session_id and token

        Raises:
            APIError: If login fails
        """
        response = self._request("POST", "/session")
        self.token = response["token"]
        return response

    def logout(self):
        """Logout and clear the session token."""
        if self.token:
            try:
                self._request("DELETE", f"/session/{self.token}")
            except Exception:
                pass
        self.token = None

    def is_authenticated(self) -> bool:
        """Check if client is authenticated."""
        return self.token is not None

    # =========================================================================
    # Chat
    # =========================================================================

    def chat(
        self,
        message: str,
        session_id: str = None,
        stream: bool = False
    ) -> Dict[str, Any]:
        """
        Send a chat message.

        Args:
            message: The message to send
            session_id: Optional session ID (uses token if not provided)
            stream: Whether to stream the response (not yet implemented)

        Returns:
            Dict containing the response

        Raises:
            AuthenticationError: If not logged in
            APIError: If request fails
        """
        self._require_auth()

        session = session_id or self.token
        response = self._request(
            "POST",
            f"/session/{session}/message",
            json={"content": message}
        )
        return response

    def chat_stream(self, message: str) -> Iterator[str]:
        """
        Send a chat message with streaming response.

        Args:
            message: The message to send

        Yields:
            Str pieces of the response

        Raises:
            AuthenticationError: If not logged in
        """
        self._require_auth()

        # For now, fall back to non-streaming
        response = self.chat(message)
        yield response.get("content", "")

    # =========================================================================
    # File Upload
    # =========================================================================

    def upload_file(
        self,
        file_path: str,
        session_id: str = None
    ) -> Dict[str, Any]:
        """
        Upload a file.

        Args:
            file_path: Path to the file to upload
            session_id: Optional session ID

        Returns:
            Dict containing upload result

        Raises:
            FileUploadError: If upload fails
        """
        self._require_auth()

        path = Path(file_path)
        if not path.exists():
            raise FileUploadError(f"File not found: {file_path}")

        with open(path, "rb") as f:
            files = {"file": (path.name, f)}
            response = self._request(
                "POST",
                "/upload-file",
                files=files
            )

        return response

    def upload_files(
        self,
        file_paths: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Upload multiple files.

        Args:
            file_paths: List of file paths to upload

        Returns:
            List of upload results
        """
        results = []
        for path in file_paths:
            try:
                result = self.upload_file(path)
                results.append(result)
            except Exception as e:
                results.append({"error": str(e), "file": path})

        return results

    # =========================================================================
    # Analytics
    # =========================================================================

    def get_analytics(self) -> Dict[str, Any]:
        """
        Get global analytics.

        Returns:
            Dict containing analytics data
        """
        return self._request("GET", "/analytics/global")

    def get_session_analytics(self, session_id: str = None) -> Dict[str, Any]:
        """
        Get session-specific analytics.

        Args:
            session_id: Session ID (uses token if not provided)

        Returns:
            Dict containing session analytics
        """
        session = session_id or self.token
        return self._request("GET", f"/analytics/session/{session}")

    def get_metrics(self) -> Dict[str, Any]:
        """
        Get detailed metrics.

        Returns:
            Dict containing metrics data
        """
        return self._request("GET", "/analytics/metrics")

    # =========================================================================
    # Search
    # =========================================================================

    def search(
        self,
        query: str,
        limit: int = 10
    ) -> Dict[str, Any]:
        """
        Search conversations.

        Args:
            query: Search query
            limit: Maximum number of results

        Returns:
            Dict containing search results
        """
        return self._request(
            "GET",
            "/search",
            params={"query": query, "limit": limit}
        )

    def index_session(self, session_id: str = None) -> Dict[str, Any]:
        """
        Index a session for search.

        Args:
            session_id: Session ID to index

        Returns:
            Dict containing indexing result
        """
        session = session_id or self.token
        return self._request("POST", f"/search/index-session?session_id={session}")

    # =========================================================================
    # Export
    # =========================================================================

    def export(
        self,
        format: str = "markdown",
        session_id: str = None
    ) -> Dict[str, Any]:
        """
        Export conversation.

        Args:
            format: Export format (markdown, json, html, text)
            session_id: Session ID to export

        Returns:
            Dict containing exported content
        """
        session = session_id or self.token
        return self._request(
            "GET",
            f"/session/{session}/export",
            params={"format": format}
        )

    def export_to_file(
        self,
        output_path: str,
        format: str = "markdown",
        session_id: str = None
    ) -> str:
        """
        Export conversation to a file.

        Args:
            output_path: Path to write the exported file
            format: Export format
            session_id: Session ID to export

        Returns:
            Path to the exported file
        """
        result = self.export(format, session_id)
        content = result.get("content", "")

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)

        return output_path

    # =========================================================================
    # Cache
    # =========================================================================

    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.

        Returns:
            Dict containing cache stats
        """
        return self._request("GET", "/cache/stats")

    def clear_cache(self) -> Dict[str, Any]:
        """
        Clear the response cache.

        Returns:
            Dict containing operation result
        """
        return self._request("DELETE", "/cache/clear")

    def cleanup_cache(self) -> Dict[str, Any]:
        """
        Clean up expired cache entries.

        Returns:
            Dict containing operation result
        """
        return self._request("DELETE", "/cache/cleanup")

    # =========================================================================
    # Health
    # =========================================================================

    def health_check(self) -> Dict[str, Any]:
        """
        Check API health.

        Returns:
            Dict containing health status
        """
        return self._request("GET", "/health")

    def is_healthy(self) -> bool:
        """
        Check if API is healthy.

        Returns:
            True if API is healthy, False otherwise
        """
        try:
            result = self.health_check()
            return result.get("status") == "healthy"
        except Exception:
            return False

    # =========================================================================
    # Internal Methods
    # =========================================================================

    def _require_auth(self):
        """Raise exception if not authenticated."""
        if not self.token:
            raise AuthenticationError("Not logged in. Call login() first.")

    def _get_headers(self) -> Dict[str, str]:
        """Get request headers with authentication."""
        headers = {"Content-Type": "application/json"}

        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        return headers

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Dict = None,
        json: Dict = None,
        files: Dict = None,
        **kwargs
    ) -> Any:
        """
        Make an API request.

        Args:
            method: HTTP method
            endpoint: API endpoint
            params: Query parameters
            json: JSON body
            files: Files to upload

        Returns:
            Parsed response JSON

        Raises:
            AuthenticationError: If authentication fails
            RateLimitError: If rate limit is exceeded
            APIError: If request fails
        """
        url = f"{self.base_url}{endpoint}"
        headers = self._get_headers()

        # Remove Content-Type for file uploads
        if files:
            headers.pop("Content-Type", None)

        try:
            response = self.session.request(
                method,
                url,
                headers=headers,
                params=params,
                json=json,
                files=files,
                timeout=self.timeout
            )

            # Handle different status codes
            if response.status_code == 401:
                raise AuthenticationError()
            elif response.status_code == 429:
                retry_after = response.headers.get("Retry-After", "60")
                raise RateLimitError(f"Rate limit exceeded. Retry after {retry_after}s")
            elif response.status_code >= 400:
                try:
                    error_data = response.json()
                    message = error_data.get("detail", response.text)
                except Exception:
                    message = response.text
                raise APIError(message, response.status_code)

            # Parse response
            if response.text:
                return response.json()
            return {}

        except requests.exceptions.Timeout:
            raise APIError("Request timed out")
        except requests.exceptions.ConnectionError:
            raise APIError(f"Could not connect to {self.base_url}")
        except PyBotchiError:
            raise
        except Exception as e:
            raise APIError(str(e))

    # =========================================================================
    # Context Manager
    # =========================================================================

    def __enter__(self):
        """Enter context manager."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit context manager."""
        self.logout()
        return False

    # =========================================================================
    # Magic Methods
    # =========================================================================

    def __repr__(self) -> str:
        """String representation."""
        auth_status = "authenticated" if self.token else "not authenticated"
        return f"PyBotchiClient(url={self.base_url}, {auth_status})"
