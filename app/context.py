"""
Extended Context for PyBotchi Agent Application

This module extends the base PyBotchi Context class to provide formal fields
for application-specific data like websockets and files, rather than using
metadata as a "junk drawer" for unstructured data.

Author: Cavin Otieno
"""

from typing import Optional, List, Any, Dict
from pydantic import BaseModel
from pybotchi import Context
from starlette.websockets import WebSocket


class ExtractedPDFData(BaseModel):
    """Formal model for extracted PDF data."""
    page: int
    text: str
    source: str = "in-memory-stream"
    metadata: Dict[str, Any] = {}


class MyContext(Context):
    """
    Extended Context class with formal fields for application-specific data.

    This class replaces the "metadata" dictionary pattern with explicit,
    typed properties. This provides:
    - Type safety for all context fields
    - Clear documentation of what data is stored
    - IDE autocomplete support
    - Better separation of concerns

    Attributes:
        websocket: Optional WebSocket connection for streaming responses
        files: List of extracted file data (PDFs, etc.)
        full_response: Accumulated response for REST API fallback
    """

    websocket: Optional[WebSocket] = None
    files: List[ExtractedPDFData] = []
    full_response: Optional[str] = None

    def add_file_data(self, file_data: List[ExtractedPDFData]) -> None:
        """Add extracted file data to the context."""
        self.files.extend(file_data)

    def get_files_context(self) -> str:
        """Generate a string representation of all uploaded files for grounding prompts."""
        if not self.files:
            return "No documents uploaded."

        context_parts = []
        for file_data in self.files:
            if isinstance(file_data, list):
                for page_data in file_data:
                    if isinstance(page_data, dict):
                        context_parts.append(f"Page {page_data.get('page', '?')}: {page_data.get('text', '')}")
                    elif hasattr(page_data, 'page'):
                        context_parts.append(f"Page {page_data.page}: {page_data.text}")
            elif isinstance(file_data, dict):
                context_parts.append(f"Page {file_data.get('page', '?')}: {file_data.get('text', '')}")
            elif hasattr(file_data, 'text'):
                context_parts.append(f"Page {file_data.page}: {file_data.text}")

        return "\n".join(context_parts) if context_parts else "No documents uploaded."

    async def send_progress(self, stage: str, progress: float, message: str) -> None:
        """Send a progress event through WebSocket if available."""
        if self.websocket:
            event = {
                "type": "progress",
                "stage": stage,
                "progress": progress,
                "message": message
            }
            await self.websocket.send_json(event)

    def has_websocket(self) -> bool:
        """Check if a WebSocket connection is available."""
        return self.websocket is not None

    def clear_response(self) -> None:
        """Clear the accumulated response for a new request."""
        self.full_response = None
