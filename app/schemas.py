"""
PyBotchi Agent Application

Author: Cavin Otieno
"""

from pydantic import BaseModel
from typing import List, Optional


class ChatMessage(BaseModel):
    """Represents a single message in a conversation."""
    role: str
    content: str


class ChatRequest(BaseModel):
    """Request model for REST chat endpoint."""
    message: str


class ChatResponse(BaseModel):
    """Response model for REST chat endpoint."""
    content: str


class SessionResponse(BaseModel):
    """Response model for session creation."""
    token: str


class PDFUploadResponse(BaseModel):
    """Response model for PDF upload."""
    status: str
    message: str
    pages_processed: Optional[int] = None


class ProgressEvent(BaseModel):
    """WebSocket progress event model."""
    type: str = "progress"
    stage: str
    progress: float
    message: str
