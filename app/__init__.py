"""
FastAPI Application Module

Author: Cavin Otieno
Email: cavin.otieno012@gmail.com
"""

import os
import uuid
import jwt
from datetime import datetime, timedelta
from io import BytesIO
from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, UploadFile, File, Depends, HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from starlette.websockets import WebSocketDisconnect
from pybotchi import LLM
from langchain_openai import AzureChatOpenAI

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

# LLM Configuration using Azure OpenAI
azure_llm = AzureChatOpenAI(
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    azure_endpoint=os.getenv("AZURE_OPENAI_API_BASE"),
    azure_deployment=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION")
)
LLM.add(base=azure_llm)

# Security configuration
SECRET_KEY = os.getenv("JWT_SECRET_KEY")
if not SECRET_KEY:
    raise ValueError("FATAL ERROR: JWT_SECRET_KEY is not set in your .env file.")

ALGORITHM = "HS256"
security = HTTPBearer()

# Session management
session_store: dict = {}


def get_session(session_id: str) -> dict:
    """
    Retrieve or create a session for the given session ID.

    Sessions maintain conversation history and document context
    across multiple requests for a user.

    Args:
        session_id: Unique session identifier

    Returns:
        Session dictionary containing the AgentSessionContext object
    """
    if session_id not in session_store:
        session_store[session_id] = {
            "ctx": AgentSessionContext(
                prompts=[{"role": "system", "content": "You are a helpful and intelligent document assistant."}]
            )
        }
    return session_store[session_id]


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
            raise HTTPException(status_code=403, detail="Invalid token payload")
        return session_id
    except jwt.PyJWTError:
        raise HTTPException(status_code=403, detail="Invalid token")


# API Endpoints

@app.post("/create-session", response_model=SessionResponse)
async def create_session():
    """
    Create a new session and return a JWT token.

    The token should be included in subsequent requests for authentication.

    Returns:
        JWT token for session authentication
    """
    session_id = str(uuid.uuid4())
    get_session(session_id)

    token = jwt.encode(
        {
            "sub": session_id,
            "exp": datetime.utcnow() + timedelta(hours=24)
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

    Args:
        websocket: WebSocket connection
        token: JWT token for session identification
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        await websocket.close(code=4001, reason="Invalid token")
        return

    session_id = payload.get("sub")
    await websocket.accept()

    session = get_session(session_id)
    ctx = session["ctx"]

    # Attach WebSocket to context for progress events
    ctx.websocket = websocket

    try:
        while True:
            data = await websocket.receive_json()
            user_message = data.get("message", "")

            if user_message:
                # Clear any previous response
                ctx.clear_response()

                # Start the orchestrator - PyBotchi handles history injection
                await ctx.start(MainOrchestrator)

    except WebSocketDisconnect:
        # Clean up WebSocket reference
        ctx.websocket = None
        print(f"WebSocket session {session_id} disconnected")
    except Exception as e:
        await websocket.send_json({
            "type": "error",
            "message": str(e)
        })
        ctx.websocket = None


@app.post("/chat", response_model=ChatResponse)
async def chat_rest(
    request: ChatRequest,
    session_id: str = Depends(get_session_id_from_token)
):
    """
    REST endpoint for chat interaction.

    Args:
        request: Chat request containing the user's message
        session_id: Session identifier from JWT token

    Returns:
        Chat response with the generated message
    """
    session = get_session(session_id)
    ctx = session["ctx"]

    # Clear previous response
    ctx.clear_response()

    # Process the request - PyBotchi handles history management
    await ctx.start(MainOrchestrator)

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
        file: PDF file upload
        session_id: Session identifier from JWT token

    Returns:
        Status message with page count
    """
    session = get_session(session_id)
    ctx = session["ctx"]

    content = await file.read()
    file_stream = BytesIO(content)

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
        Status message
    """
    return {"status": "healthy"}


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

    session = get_session(session_id)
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
