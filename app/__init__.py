"""
FastAPI Application Module

Author: Cavin Otieno
Email: cavin.otieno012@gmail.com
"""

import os
import uuid
import jwt
import asyncio
import time
from datetime import datetime, timedelta
from io import BytesIO
from typing import Optional, Dict, Callable
from functools import wraps
from collections import defaultdict
from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, UploadFile, File, Depends, HTTPException, Security, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse
from starlette.websockets import WebSocketDisconnect
from starlette.middleware.base import BaseHTTPMiddleware
from pybotchi import LLM
from pybotchi.exceptions import ContextLimitExceededError
from langchain_openai import AzureChatOpenAI
from pypdf import PdfReader, PyPdfError

from .agent_orchestrator import MainOrchestrator
from .schemas import ChatRequest, ChatResponse, SessionResponse, PDFUploadResponse
from .context import AgentSessionContext

load_dotenv()

# Application initialization
app = FastAPI(
    title="PyBotchi Agent API",
    description="Intent-based AI agent with document processing capabilities",
    version="1.0.0"
)


# =============================================================================
# CONFIGURATION & VALIDATION
# =============================================================================

# Security configuration
SECRET_KEY = os.getenv("JWT_SECRET_KEY")
if not SECRET_KEY:
    raise ValueError("FATAL ERROR: JWT_SECRET_KEY is not set in your .env file.")

# Enforce minimum key length for security
if len(SECRET_KEY) < 32:
    raise ValueError("FATAL ERROR: JWT_SECRET_KEY must be at least 32 characters for security.")

ALGORITHM = "HS256"
security = HTTPBearer()

# File upload limits
MAX_FILE_SIZE_MB = 10
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

# Session configuration
SESSION_EXPIRY_HOURS = 24
SESSION_CLEANUP_INTERVAL_SECONDS = 3600  # Run cleanup every hour

# Rate limiting configuration
RATE_LIMIT_WINDOW_SECONDS = 60
RATE_LIMIT_MAX_REQUESTS = 30


# =============================================================================
# LLM CONFIGURATION
# =============================================================================

def get_llm_config() -> dict:
    """Get LLM configuration from environment variables."""
    return {
        "api_key": os.getenv("AZURE_OPENAI_API_KEY"),
        "azure_endpoint": os.getenv("AZURE_OPENAI_API_BASE"),
        "azure_deployment": os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"),
        "api_version": os.getenv("AZURE_OPENAI_API_VERSION")
    }


def validate_llm_config() -> bool:
    """Validate that all required LLM configuration is present."""
    config = get_llm_config()
    required = ["api_key", "azure_endpoint", "azure_deployment", "api_version"]
    return all(config.get(key) for key in required)


# Initialize LLM if configuration is valid
llm_initialized = False
if validate_llm_config():
    config = get_llm_config()
    azure_llm = AzureChatOpenAI(
        api_key=config["api_key"],
        azure_endpoint=config["azure_endpoint"],
        azure_deployment=config["azure_deployment"],
        api_version=config["api_version"]
    )
    LLM.add(base=azure_llm)
    llm_initialized = True
else:
    print("WARNING: Azure OpenAI not configured. LLM features will be unavailable.")


# =============================================================================
# SESSION MANAGEMENT WITH EXPIRATION
# =============================================================================

class SessionManager:
    """
    Manages sessions with automatic expiration cleanup.

    This addresses the memory leak issue where session_store grew indefinitely.
    Sessions are automatically cleaned up when they expire.
    """

    def __init__(self, expiry_hours: int = 24):
        self._store: Dict[str, dict] = {}
        self._expiry_hours = expiry_hours
        self._cleanup_task: Optional[asyncio.Task] = None

    def get_session(self, session_id: str) -> dict:
        """
        Retrieve or create a session for the given session ID.

        Args:
            session_id: Unique session identifier

        Returns:
            Session dictionary containing the AgentSessionContext object
        """
        if session_id not in self._store:
            self._store[session_id] = {
                "ctx": AgentSessionContext(
                    prompts=[{"role": "system", "content": "You are a helpful and intelligent document assistant."}]
                ),
                "created_at": datetime.utcnow(),
                "last_accessed": datetime.utcnow(),
                "token_count": 0
            }
        else:
            # Update last accessed time
            self._store[session_id]["last_accessed"] = datetime.utcnow()

        return self._store[session_id]

    def delete_session(self, session_id: str) -> bool:
        """
        Delete a session explicitly.

        Args:
            session_id: Session ID to delete

        Returns:
            True if session was deleted, False if not found
        """
        if session_id in self._store:
            del self._store[session_id]
            return True
        return False

    def cleanup_expired_sessions(self) -> int:
        """
        Remove all expired sessions.

        Returns:
            Number of sessions cleaned up
        """
        expiry_threshold = datetime.utcnow() - timedelta(hours=self._expiry_hours)
        expired_ids = [
            session_id
            for session_id, data in self._store.items()
            if data["last_accessed"] < expiry_threshold
        ]

        for session_id in expired_ids:
            del self._store[session_id]

        if expired_ids:
            print(f"Cleaned up {len(expired_ids)} expired sessions")

        return len(expired_ids)

    @property
    def session_count(self) -> int:
        """Get current number of active sessions."""
        return len(self._store)

    async def start_cleanup_task(self):
        """Start background task for periodic session cleanup."""
        async def cleanup_loop():
            while True:
                await asyncio.sleep(SESSION_CLEANUP_INTERVAL_SECONDS)
                self.cleanup_expired_sessions()

        self._cleanup_task = asyncio.create_task(cleanup_loop())

    async def stop_cleanup_task(self):
        """Stop the background cleanup task."""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass


# Global session manager instance
session_manager = SessionManager(expiry_hours=SESSION_EXPIRY_HOURS)


# =============================================================================
# RATE LIMITING
# =============================================================================

class RateLimiter:
    """
    Simple in-memory rate limiter using sliding window.

    This protects against abuse and brute-force attempts.
    """

    def __init__(self, window_seconds: int = 60, max_requests: int = 30):
        self._window = window_seconds
        self._max = max_requests
        self._requests: Dict[str, list] = defaultdict(list)

    def _cleanup_old_requests(self, key: str) -> None:
        """Remove requests outside the current window."""
        cutoff = time.time() - self._window
        self._requests[key] = [
            req_time for req_time in self._requests[key]
            if req_time > cutoff
        ]

    def is_allowed(self, key: str) -> tuple[bool, int]:
        """
        Check if a request is allowed for the given key.

        Args:
            key: Identifier (e.g., IP address, session ID)

        Returns:
            Tuple of (is_allowed, remaining_requests)
        """
        self._cleanup_old_requests(key)
        current_count = len(self._requests[key])

        if current_count >= self._max:
            return False, 0

        self._requests[key].append(time.time())
        return True, self._max - current_count - 1

    def get_retry_after(self, key: str) -> int:
        """Get seconds until next request is allowed."""
        if not self._requests[key]:
            return 0

        oldest = min(self._requests[key])
        cutoff = oldest + self._window
        return max(0, int(cutoff - time.time()))


# Global rate limiter
rate_limiter = RateLimiter(
    window_seconds=RATE_LIMIT_WINDOW_SECONDS,
    max_requests=RATE_LIMIT_MAX_REQUESTS
)


def rate_limit_dependency(request: Request) -> str:
    """
    FastAPI dependency for rate limiting.

    Args:
        request: FastAPI request object

    Returns:
        Client IP address

    Raises:
        HTTPException: If rate limit exceeded
    """
    client_ip = request.client.host if request.client else "unknown"

    allowed, remaining = rate_limiter.is_allowed(client_ip)

    if not allowed:
        retry_after = rate_limiter.get_retry_after(client_ip)
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded. Retry after {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)}
        )

    return client_ip


# =============================================================================
# EXCEPTION HANDLERS
# =============================================================================

class LLMError(Exception):
    """Custom exception for LLM-related errors."""
    pass


class PDFProcessingError(Exception):
    """Custom exception for PDF processing errors."""
    pass


class IntentDetectionError(Exception):
    """Custom exception for intent detection failures."""
    pass


@app.exception_handler(LLMError)
async def llm_error_handler(request: Request, exc: LLMError):
    """Handle LLM-related errors gracefully."""
    return JSONResponse(
        status_code=503,
        content={
            "error": "LLM Service Unavailable",
            "message": str(exc),
            "type": "llm_error"
        }
    )


@app.exception_handler(PDFProcessingError)
async def pdf_error_handler(request: Request, exc: PDFProcessingError):
    """Handle PDF processing errors gracefully."""
    return JSONResponse(
        status_code=422,
        content={
            "error": "PDF Processing Error",
            "message": str(exc),
            "type": "pdf_error"
        }
    )


@app.exception_handler(ContextLimitExceededError)
async def context_limit_handler(request: Request, exc: ContextLimitExceededError):
    """Handle context limit exceeded errors."""
    return JSONResponse(
        status_code=413,
        content={
            "error": "Context Limit Exceeded",
            "message": "Conversation history is too long. Please start a new session.",
            "type": "context_limit"
        }
    )


@app.exception_handler(Exception)
async def general_error_handler(request: Request, exc: Exception):
    """Handle unexpected errors without exposing internal details."""
    # Log the actual error for debugging
    print(f"Unexpected error: {type(exc).__name__}: {str(exc)}")

    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "message": "An unexpected error occurred. Please try again.",
            "type": "internal_error"
        }
    )


# =============================================================================
# AUTHENTICATION
# =============================================================================

def get_session_id_from_token(
    credentials: HTTPAuthorizationCredentials = Security(security)
) -> str:
    """
    Extract session ID from JWT token.

    Args:
        credentials: HTTP Bearer token credentials

    Returns:
        Session ID extracted from token

    Raises:
        HTTPException: If token is invalid
    """
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        session_id = payload.get("sub")
        if not session_id:
            raise HTTPException(status_code=403, detail="Invalid token payload: missing session ID")
        return session_id
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired. Please create a new session.")
    except jwt.PyJWTError as e:
        raise HTTPException(status_code=403, detail=f"Invalid token: {str(e)}")


# =============================================================================
# LIFECYCLE EVENTS
# =============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize resources on application startup."""
    await session_manager.start_cleanup_task()
    print(f"Session cleanup started. Managing {session_manager.session_count} sessions.")


@app.on_event("shutdown")
async def shutdown_event():
    """Clean up resources on application shutdown."""
    await session_manager.stop_cleanup_task()
    print("Session cleanup stopped.")


# =============================================================================
# API ENDPOINTS
# =============================================================================

@app.post("/create-session", response_model=SessionResponse)
async def create_session():
    """
    Create a new session and return a JWT token.

    The token should be included in subsequent requests for authentication.

    Returns:
        JWT token for session authentication
    """
    session_id = str(uuid.uuid4())
    session_manager.get_session(session_id)

    token = jwt.encode(
        {
            "sub": session_id,
            "iat": datetime.utcnow(),
            "exp": datetime.utcnow() + timedelta(hours=SESSION_EXPIRY_HOURS)
        },
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return SessionResponse(token=token)


@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket, token: str):
    """
    WebSocket endpoint for real-time streaming chat.

    The user's message is automatically added to the conversation history
    by the PyBotchi framework. Progress events are sent through the
    WebSocket for long-running operations.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        await websocket.close(code=4002, reason="Token has expired")
        return
    except jwt.PyJWTError:
        await websocket.close(code=4001, reason="Invalid token")
        return

    session_id = payload.get("sub")
    await websocket.accept()

    session = session_manager.get_session(session_id)
    ctx = session["ctx"]

    # Attach WebSocket to context for progress events
    ctx.websocket = websocket

    try:
        while True:
            try:
                data = await websocket.receive_json()
            except Exception:
                # Handle malformed JSON
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid JSON format. Expected: {\"message\": \"...\"}"
                })
                continue

            user_message = data.get("message", "")

            if user_message:
                # Clear any previous response
                ctx.clear_response()

                try:
                    # Start the orchestrator - PyBotchi handles history injection
                    await ctx.start(MainOrchestrator)
                except ContextLimitExceededError:
                    await websocket.send_json({
                        "type": "error",
                        "message": "Context limit exceeded. Please start a new session."
                    })
                except Exception as e:
                    await websocket.send_json({
                        "type": "error",
                        "message": f"Processing error: {str(e)}"
                    })
            else:
                await websocket.send_json({
                    "type": "error",
                    "message": "Empty message received"
                })

    except WebSocketDisconnect:
        pass  # Normal disconnection
    except Exception as e:
        print(f"WebSocket error for session {session_id}: {e}")
    finally:
        # Ensure WebSocket cleanup with try/finally
        ctx.websocket = None


@app.post("/chat", response_model=ChatResponse)
async def chat_rest(
    request: ChatRequest,
    session_id: str = Depends(get_session_id_from_token),
    client_ip: str = Depends(rate_limit_dependency)
):
    """
    REST endpoint for chat interaction.

    Args:
        request: Chat request containing the user's message
        session_id: Session identifier from JWT token
        client_ip: Client IP for rate limiting

    Returns:
        Chat response with the generated message
    """
    if not llm_initialized:
        raise HTTPException(
            status_code=503,
            detail="LLM service not configured. Please check environment variables."
        )

    session = session_manager.get_session(session_id)
    ctx = session["ctx"]

    # Clear previous response
    ctx.clear_response()

    try:
        # Process the request - PyBotchi handles history management
        await ctx.start(MainOrchestrator)
    except ContextLimitExceededError:
        raise HTTPException(
            status_code=413,
            detail="Context limit exceeded. Please start a new session."
        )

    return ChatResponse(
        content=ctx.full_response or "No response generated."
    )


@app.post("/upload-pdf", response_model=PDFUploadResponse)
async def upload_pdf(
    file: UploadFile = File(...),
    session_id: str = Depends(get_session_id_from_token)
):
    """
    Upload and process a PDF file.

    The extracted text is stored in the session context and used
    to ground subsequent chat responses.

    Args:
        file: PDF file upload (max 10MB)
        session_id: Session identifier from JWT token

    Returns:
        Status message with page count
    """
    # Read content to check size
    content = await file.read()
    file_size = len(content)

    # Check file size limit
    if file_size > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {MAX_FILE_SIZE_MB}MB."
        )

    # Validate it's a PDF
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported."
        )

    file_stream = BytesIO(content)

    # Validate PDF is readable
    try:
        reader = PdfReader(file_stream)
        # Check if PDF is encrypted
        if reader.is_encrypted:
            raise HTTPException(
                status_code=422,
                detail="Password-protected PDFs are not supported."
            )
    except PyPdfError as e:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid or corrupted PDF file: {str(e)}"
        )

    session = session_manager.get_session(session_id)
    ctx = session["ctx"]

    # Reset stream position
    file_stream.seek(0)

    # Process with the orchestrator
    await ctx.start(MainOrchestrator, file_stream=file_stream)

    page_count = len(ctx.files)

    return PDFUploadResponse(
        status="success",
        message=f"PDF processed successfully. {page_count} pages extracted.",
        pages_processed=page_count
    )


@app.get("/health")
async def health_check():
    """
    Health check endpoint.

    Returns:
        Status message with service health details
    """
    return {
        "status": "healthy",
        "llm_configured": llm_initialized,
        "active_sessions": session_manager.session_count,
        "version": "1.0.0"
    }


@app.delete("/session/{session_id}")
async def delete_session(
    session_id: str,
    token: str = Depends(get_session_id_from_token)
):
    """
    Delete a session explicitly.

    Args:
        session_id: Session ID to delete
        token: JWT token for authentication

    Returns:
        Success message
    """
    # Verify the token belongs to this session
    if session_id != token:
        raise HTTPException(status_code=403, detail="Session mismatch")

    deleted = session_manager.delete_session(session_id)

    if deleted:
        return {"status": "success", "message": "Session deleted"}
    else:
        raise HTTPException(status_code=404, detail="Session not found")


@app.get("/session/{session_id}/files")
async def list_session_files(
    session_id: str,
    token: str = Depends(get_session_id_from_token)
):
    """
    List files uploaded in the current session.

    Args:
        session_id: Session identifier
        token: JWT token for authentication

    Returns:
        List of uploaded files with metadata
    """
    if session_id != token:
        raise HTTPException(status_code=403, detail="Session mismatch")

    session = session_manager.get_session(session_id)
    ctx = session["ctx"]

    files_info = []
    for i, file_data in enumerate(ctx.files):
        if isinstance(file_data, list):
            files_info.append({
                "index": i,
                "type": "pdf",
                "pages": len(file_data)
            })
        else:
            files_info.append({
                "index": i,
                "type": "unknown",
                "pages": 1
            })

    return {"files": files_info, "total": len(files_info)}
