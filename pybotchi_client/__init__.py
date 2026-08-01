# =============================================================================
# PyBotchi Client SDK
# Author: Cavin Otieno
# =============================================================================

"""
PyBotchi Python Client SDK

A Python client library for the PyBotchi API.
Provides easy-to-use interfaces for all PyBotchi features.

Usage:
    from pybotchi_client import PyBotchiClient

    client = PyBotchiClient("http://localhost:8000")
    client.login()
    response = client.chat("Hello!")
    print(response)
"""

__version__ = "1.0.0"
__author__ = "Cavin Otieno"
__email__ = "cavin.otieno012@gmail.com"

from .client import PyBotchiClient
from .exceptions import (
    PyBotchiError,
    AuthenticationError,
    RateLimitError,
    APIError
)

__all__ = [
    "PyBotchiClient",
    "PyBotchiError",
    "AuthenticationError",
    "RateLimitError",
    "APIError"
]
