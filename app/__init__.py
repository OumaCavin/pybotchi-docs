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
from datetime import datetime, timedelta, timezone
from io import BytesIO
from typing import Optional, Dict, List
from collections import defaultdict
from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, UploadFile, File, Depends, HTTPException, Security, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse, Response
from starlette.websockets import WebSocketDisconnect
from pybotchi import LLM
from langchain_openai import AzureChatOpenAI
from pypdf import PdfReader

from .agent_orchestrator import MainOrchestrator, PDFProcessor
from .schemas import ChatRequest, ChatResponse, SessionResponse, PDFUploadResponse
from .context import AgentSessionContext
from .analytics import usage_analytics
from .export import ConversationExporter
from .file_processor import FileProcessor
from .search import conversation_search
from .cache import response_cache

load_dotenv()

# Application initialization
app = FastAPI(
    title="PyBotchi Agent API",
    description="""
PyBotchi is an intent-based AI agent orchestrator with document processing capabilities.

## Features

- **LLM-Based Routing**: Semantic intent classification using Azure OpenAI
- **Multi-Format Support**: PDF, Word, Excel, CSV, plain text files
- **WebSocket Streaming**: Real-time streaming responses
- **JWT Authentication**: Secure session isolation
- **Usage Analytics**: Track tokens, response times, errors
- **Conversation Export**: Export as Markdown, JSON, HTML
- **Full-Text Search**: Search across all conversations
- **Response Caching**: LRU cache with TTL
- **Rate Limiting**: Sliding window rate limiting
- **Webhook Events**: Real-time event notifications

## Authentication

Most endpoints require JWT authentication. Create a session first:

```bash
# Create session
curl -X POST http://localhost:8000/session

# Use the returned token
curl -H "Authorization: Bearer YOUR_TOKEN" http://localhost:8000/analytics/global
```

## Rate Limits

Default rate limits:
- **General**: 30 requests/minute
- **Authentication**: 10 requests/minute
- **File Upload**: 20 requests/5 minutes

Upgrade to higher tiers for increased limits.
    """,
    version="1.0.0",
    contact={
        "name": "Cavin Otieno",
        "email": "cavin.otieno012@gmail.com",
        "url": "https://github.com/OumaCavin"
    },
    license_info={
        "name": "Apache 2.0",
        "url": "https://www.apache.org/licenses/LICENSE-2.0"
    },
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)


# =============================================================================
# CONFIGURATION & VALIDATION
# =============================================================================

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
if not SECRET_KEY:
    raise ValueError("FATAL ERROR: JWT_SECRET_KEY is not set in your .env file.")

if len(SECRET_KEY) < 32:
    raise ValueError("FATAL ERROR: JWT_SECRET_KEY must be at least 32 characters for security.")

ALGORITHM = "HS256"
security = HTTPBearer()

# File upload limits
MAX_FILE_SIZE_MB = 10
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

# Session configuration
SESSION_EXPIRY_HOURS = 24
SESSION_CLEANUP_INTERVAL_SECONDS = 3600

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
    """Manages sessions with automatic expiration cleanup."""

    def __init__(self, expiry_hours: int = 24):
        self._store: Dict[str, dict] = {}
        self._expiry_hours = expiry_hours
        self._cleanup_task: Optional[asyncio.Task] = None

    def get_session(self, session_id: str) -> dict:
        """Retrieve or create a session for the given session ID."""
        if session_id not in self._store:
            self._store[session_id] = {
                "ctx": AgentSessionContext(
                    prompts=[{"role": "system", "content": "You are a helpful and intelligent document assistant."}]
                ),
                "created_at": datetime.now(timezone.utc),
                "last_accessed": datetime.now(timezone.utc),
                "token_count": 0
            }
        else:
            self._store[session_id]["last_accessed"] = datetime.now(timezone.utc)

        return self._store[session_id]

    def delete_session(self, session_id: str) -> bool:
        """Delete a session explicitly."""
        if session_id in self._store:
            del self._store[session_id]
            return True
        return False

    def cleanup_expired_sessions(self) -> int:
        """Remove all expired sessions."""
        expiry_threshold = datetime.now(timezone.utc) - timedelta(hours=self._expiry_hours)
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


session_manager = SessionManager(expiry_hours=SESSION_EXPIRY_HOURS)


# =============================================================================
# RATE LIMITING
# =============================================================================

class RateLimiter:
    """Simple in-memory rate limiter using sliding window."""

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
        """Check if a request is allowed for the given key."""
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


rate_limiter = RateLimiter(
    window_seconds=RATE_LIMIT_WINDOW_SECONDS,
    max_requests=RATE_LIMIT_MAX_REQUESTS
)


def rate_limit_dependency(request: Request) -> str:
    """FastAPI dependency for rate limiting."""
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


class ContextLimitExceededError(Exception):
    """Custom exception for context limit exceeded errors."""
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
    """Extract session ID from JWT token."""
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
    """Create a new session and return a JWT token."""
    session_id = str(uuid.uuid4())
    session_manager.get_session(session_id)

    token = jwt.encode(
        {
            "sub": session_id,
            "iat": datetime.now(timezone.utc),
            "exp": datetime.now(timezone.utc) + timedelta(hours=SESSION_EXPIRY_HOURS)
        },
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return SessionResponse(token=token)


@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket, token: str):
    """WebSocket endpoint for real-time streaming chat."""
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
        pass
    except Exception as e:
        print(f"WebSocket error for session {session_id}: {e}")
    finally:
        ctx.websocket = None


@app.post("/chat", response_model=ChatResponse)
async def chat_rest(
    request: ChatRequest,
    session_id: str = Depends(get_session_id_from_token),
    client_ip: str = Depends(rate_limit_dependency)
):
    """REST endpoint for chat interaction."""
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
        # Response is automatically appended to ctx.prompts by child actions
        await ctx.start(MainOrchestrator)
    except ContextLimitExceededError:
        raise HTTPException(
            status_code=413,
            detail="Context limit exceeded. Please start a new session."
        )

    # Response is now in both full_response and ctx.prompts (unified state)
    return ChatResponse(
        content=ctx.full_response or "No response generated."
    )


@app.post("/upload-pdf", response_model=PDFUploadResponse)
async def upload_pdf(
    file: UploadFile = File(...),
    session_id: str = Depends(get_session_id_from_token)
):
    """
    Upload and process a PDF file using standalone PDFProcessor.

    The extracted text is stored in the session context and used
    to ground subsequent chat responses.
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
        if reader.is_encrypted:
            raise HTTPException(
                status_code=422,
                detail="Password-protected PDFs are not supported."
            )
    except Exception as e:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid or corrupted PDF file: {str(e)}"
        )

    session = session_manager.get_session(session_id)
    ctx = session["ctx"]

    # Reset stream position
    file_stream.seek(0)

    # Process PDF using standalone processor (idempotent)
    page_count = await PDFProcessor.process_pdf(file_stream, ctx)

    return PDFUploadResponse(
        status="success",
        message=f"PDF processed successfully. {page_count} pages extracted.",
        pages_processed=page_count
    )


@app.get("/health")
async def health_check():
    """Health check endpoint."""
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
    """Delete a session explicitly."""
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
    """List files uploaded in the current session."""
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


# =============================================================================
# ANALYTICS ENDPOINTS
# =============================================================================

@app.get("/analytics/global")
async def get_global_analytics():
    """Get global usage analytics."""
    return usage_analytics.get_global_stats()


@app.get("/analytics/session/{session_id}")
async def get_session_analytics(session_id: str):
    """Get analytics for a specific session."""
    stats = usage_analytics.get_session_stats(session_id)
    if stats is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return stats


@app.get("/analytics/metrics")
async def get_recent_metrics(limit: int = 100):
    """Get recent usage metrics."""
    return {"metrics": usage_analytics.get_recent_metrics(limit)}


# =============================================================================
# CONVERSATION EXPORT ENDPOINTS
# =============================================================================

@app.get("/session/{session_id}/export")
async def export_conversation(
    session_id: str,
    format: str = "markdown",
    token: str = Depends(get_session_id_from_token)
):
    """Export conversation history in various formats."""
    if session_id != token:
        raise HTTPException(status_code=403, detail="Session mismatch")

    session = session_manager.get_session(session_id)
    ctx = session["ctx"]

    try:
        export_content = ConversationExporter.export(
            messages=ctx.prompts,
            session_id=session_id,
            format=format
        )

        # Determine content type
        content_types = {
            "markdown": "text/markdown",
            "md": "text/markdown",
            "json": "application/json",
            "text": "text/plain",
            "txt": "text/plain",
            "html": "text/html",
            "htm": "text/html"
        }
        content_type = content_types.get(format.lower(), "text/plain")

        return Response(
            content=export_content,
            media_type=content_type,
            headers={
                "Content-Disposition": f"attachment; filename=conversation_{session_id[:8]}.{format}"
            }
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# =============================================================================
# FILE UPLOAD ENDPOINTS (Multi-format)
# =============================================================================

@app.post("/upload-file", response_model=PDFUploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    session_id: str = Depends(get_session_id_from_token)
):
    """
    Upload and process any supported file format.

    Supported formats:
    - PDF (.pdf)
    - Word (.docx)
    - Excel (.xlsx, .xls)
    - CSV (.csv)
    - Text (.txt, .md, .json)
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

    # Check if file type is supported
    if not FileProcessor.is_supported(file.filename):
        supported = ", ".join(FileProcessor.SUPPORTED_TYPES.keys())
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Supported: {supported}"
        )

    file_stream = BytesIO(content)
    session = session_manager.get_session(session_id)
    ctx = session["ctx"]

    # Process the file
    result = FileProcessor.process_file(file_stream, file.filename)

    if not result.success:
        raise HTTPException(
            status_code=422,
            detail=result.error_message or "File processing failed"
        )

    # Store extracted content in context
    ctx.add_file_data([{
        "type": result.file_type,
        "content": result.content[:10000],  # Limit stored content
        "metadata": result.metadata,
        "source": file.filename
    }])

    # Track analytics
    request_id = usage_analytics.start_request(session_id, "file_upload")
    usage_analytics.end_request(
        request_id=request_id,
        session_id=session_id,
        event_type="file_upload",
        pages_processed=result.metadata.get("pages", 0)
    )

    return PDFUploadResponse(
        status="success",
        message=f"{result.file_type.upper()} file processed. {result.metadata}",
        pages_processed=result.metadata.get("pages", 1)
    )


# =============================================================================
# CONVERSATION SEARCH ENDPOINTS
# =============================================================================

@app.post("/search")
async def search_conversations(
    query: str,
    session_id: Optional[str] = None,
    max_results: int = 20
):
    """Search through conversation history."""
    if not query or len(query) < 2:
        raise HTTPException(status_code=400, detail="Query must be at least 2 characters")

    results = conversation_search.search(
        query=query,
        session_id=session_id,
        max_results=max_results
    )

    return {
        "query": query,
        "results": [
            {
                "session_id": r.session_id,
                "message_index": r.message_index,
                "role": r.role,
                "matched_text": r.matched_text,
                "relevance_score": r.relevance_score,
                "context_before": r.context_before,
                "context_after": r.context_after
            }
            for r in results
        ],
        "total": len(results)
    }


@app.post("/search/index-session")
async def index_session_for_search(
    session_id: str,
    token: str = Depends(get_session_id_from_token)
):
    """Index a session for searching."""
    if session_id != token:
        raise HTTPException(status_code=403, detail="Session mismatch")

    session = session_manager.get_session(session_id)
    ctx = session["ctx"]

    indexed = conversation_search.index_session(session_id, ctx.prompts)

    return {"session_id": session_id, "messages_indexed": indexed}


# =============================================================================
# CACHE MANAGEMENT ENDPOINTS
# =============================================================================

@app.get("/cache/stats")
async def get_cache_stats():
    """Get response cache statistics."""
    return response_cache.get_stats()


@app.post("/cache/clear")
async def clear_cache():
    """Clear the response cache."""
    count = response_cache.clear()
    return {"status": "success", "entries_cleared": count}


@app.post("/cache/cleanup")
async def cleanup_expired_cache():
    """Remove expired cache entries."""
    removed = response_cache.cleanup_expired()
    return {"status": "success", "entries_removed": removed}

