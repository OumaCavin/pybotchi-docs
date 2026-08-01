# =============================================================================
# PyBotchi Client Exceptions
# Author: Cavin Otieno
# =============================================================================

"""Custom exceptions for the PyBotchi client."""


class PyBotchiError(Exception):
    """Base exception for PyBotchi client errors."""

    def __init__(self, message: str, status_code: int = None):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class AuthenticationError(PyBotchiError):
    """Raised when authentication fails."""

    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message, status_code=401)


class RateLimitError(PyBotchiError):
    """Raised when rate limit is exceeded."""

    def __init__(self, message: str = "Rate limit exceeded"):
        super().__init__(message, status_code=429)


class APIError(PyBotchiError):
    """Raised when API returns an error."""

    def __init__(self, message: str, status_code: int = None):
        super().__init__(message, status_code)


class FileUploadError(PyBotchiError):
    """Raised when file upload fails."""

    def __init__(self, message: str = "File upload failed"):
        super().__init__(message)


class SessionError(PyBotchiError):
    """Raised when session operations fail."""

    def __init__(self, message: str = "Session error"):
        super().__init__(message)
