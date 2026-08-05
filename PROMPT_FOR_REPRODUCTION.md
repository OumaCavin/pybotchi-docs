# PyBotchi Project - Complete Reproduction Prompt

Author: Cavin Otieno

This document contains a comprehensive prompt that can be used to reproduce the entire PyBotchi project from scratch. An LLM can follow this prompt to build the complete AI Agent Orchestration Framework.

---

# COMPREHENSIVE PROJECT REPRODUCTION PROMPT

## Project Overview

Build **PyBotchi** - an AI Agent Orchestration Framework with state management, routing capabilities, REST API, Python SDK, CLI tool, and multiple deployment options.

## Project Specifications

### Core Technology Stack

- **Framework**: Python 3.12+ with FastAPI
- **AI Integration**: Azure OpenAI (GPT-4 compatible)
- **Session Management**: JWT-based authentication
- **Caching**: In-memory cache with TTL
- **Rate Limiting**: Redis-based distributed rate limiting
- **Deployment**: Docker, Railway, cloud-native

### Project Name and Identity

- **Project Name**: PyBotchi
- **Author**: Cavin Otieno
- **Email**: cavin.otieno012@gmail.com
- **GitHub**: OumaCavin
- **Description**: AI Agent Orchestration Framework with state management and intelligent routing

---

## PART 1: PROJECT STRUCTURE

### Directory Structure to Create

```
pybotchi/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application entry
│   ├── config.py               # Configuration management
│   ├── models/
│   │   ├── __init__.py
│   │   ├── schemas.py          # Pydantic models
│   │   └── states.py           # State management models
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── session.py          # Session endpoints
│   │   ├── chat.py             # Chat endpoints
│   │   ├── analytics.py        # Analytics endpoints
│   │   ├── search.py           # Search endpoints
│   │   └── export.py           # Export endpoints
│   ├── services/
│   │   ├── __init__.py
│   │   ├── agent.py            # Agent orchestration
│   │   ├── state.py            # State management
│   │   ├── routing.py          # Routing logic
│   │   └── cache.py            # Cache service
│   ├── middleware/
│   │   ├── __init__.py
│   │   ├── auth.py             # JWT authentication
│   │   └── rate_limit.py       # Rate limiting
│   └── utils/
│       ├── __init__.py
│       └── helpers.py          # Utility functions
├── cli/
│   └── pybotchi_cli.py         # Command-line interface
├── pybotchi_client/
│   ├── __init__.py
│   ├── client.py               # Python SDK client
│   ├── exceptions.py           # Custom exceptions
│   ├── SDK_GUIDE.md            # SDK documentation
│   └── CLI_GUIDE.md            # CLI documentation
├── tests/
│   ├── __init__.py
│   ├── test_session.py
│   ├── test_chat.py
│   └── test_routing.py
├── examples/
│   ├── simple_state_example.py
│   ├── routing_example.py
│   └── lifecycle_hooks_example.py
├── docs/                        # Documentation files
├── .github/
│   └── workflows/
│       ├── ci.yml              # Main CI/CD pipeline
│       ├── test.yml            # Test coverage
│       ├── sdk-publish.yml     # PyPI publishing
│       ├── cli-release.yml     # CLI releases
│       └── deploy-railway.yml  # Railway deployment
├── railway.json                # Railway config
├── Dockerfile                  # Docker image
├── docker-compose.yml          # Docker compose
├── requirements.txt            # Python dependencies
├── setup.py                   # SDK packaging
├── README.md                   # Main documentation
├── ARCHITECTURE.md             # Architecture docs
├── DEPLOYMENT.md               # Deployment guide
└── EXAMPLES.md                 # Examples index
```

---

## PART 2: CORE APPLICATION CODE

### 2.1 Main Application (app/main.py)

```python
"""
PyBotchi - AI Agent Orchestration Framework
Author: Cavin Otieno
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.routers import session, chat, analytics, search, export
from app.middleware.auth import JWTAuthMiddleware
from app.middleware.rate_limit import RateLimitMiddleware

app = FastAPI(
    title="PyBotchi",
    description="AI Agent Orchestration Framework",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(RateLimitMiddleware)

app.include_router(session.router, prefix="/session", tags=["Session"])
app.include_router(chat.router, prefix="/chat", tags=["Chat"])
app.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
app.include_router(search.router, prefix="/search", tags=["Search"])
app.include_router(export.router, prefix="/export", tags=["Export"])

@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": "1.0.0"}

@app.get("/")
async def root():
    return {"message": "PyBotchi API", "docs": "/docs"}
```

### 2.2 Configuration (app/config.py)

```python
"""
Configuration management
Author: Cavin Otieno
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # API Settings
    API_TITLE: str = "PyBotchi"
    API_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Azure OpenAI
    AZURE_OPENAI_ENDPOINT: Optional[str] = None
    AZURE_OPENAI_KEY: Optional[str] = None
    AZURE_OPENAI_DEPLOYMENT: str = "gpt-4"
    AZURE_OPENAI_API_VERSION: str = "2024-02-15-preview"

    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_PER_MINUTE: int = 60

    # Cache
    CACHE_ENABLED: bool = True
    CACHE_TTL_SECONDS: int = 300

    # Redis (optional)
    REDIS_URL: Optional[str] = None

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
```

### 2.3 Session Management (app/routers/session.py)

```python
"""
Session management endpoints
Author: Cavin Otieno
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from datetime import datetime, timedelta
import jwt
from app.config import settings
from app.services.state import StateManager

router = APIRouter()
state_manager = StateManager()

class SessionResponse(BaseModel):
    session_id: str
    token: str
    expires_at: str

class MessageRequest(BaseModel):
    content: str
    metadata: dict = {}

@router.post("/session", response_model=SessionResponse)
async def create_session():
    """Create a new session and return JWT token."""
    session_id = f"session_{datetime.utcnow().timestamp()}"
    expires = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    token = jwt.encode(
        {"session_id": session_id, "exp": expires},
        settings.SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )

    state_manager.create_session(session_id)

    return SessionResponse(
        session_id=session_id,
        token=token,
        expires_at=expires.isoformat()
    )

@router.delete("/session/{session_id}")
async def delete_session(session_id: str):
    """Delete a session."""
    state_manager.delete_session(session_id)
    return {"message": "Session deleted"}

@router.post("/session/{session_id}/message")
async def send_message(session_id: str, request: MessageRequest):
    """Send a message and get AI response."""
    state_manager.add_message(session_id, "user", request.content)

    # Get AI response (simplified - implement full agent logic)
    response = await get_ai_response(request.content, session_id)

    state_manager.add_message(session_id, "assistant", response)

    return {"session_id": session_id, "content": response}

async def get_ai_response(content: str, session_id: str) -> str:
    """Get AI response using Azure OpenAI."""
    # Implement Azure OpenAI integration here
    return f"Response to: {content}"
```

### 2.4 Agent Service (app/services/agent.py)

```python
"""
Agent orchestration service
Author: Cavin Otieno
"""

from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum

class AgentRole(Enum):
    COORDINATOR = "coordinator"
    SPECIALIST = "specialist"
    FALLBACK = "fallback"

@dataclass
class Agent:
    name: str
    role: AgentRole
    handle: Callable
    description: str = ""
    keywords: List[str] = field(default_factory=list)

class AgentOrchestrator:
    """Orchestrates multiple agents for complex tasks."""

    def __init__(self):
        self.agents: Dict[str, Agent] = {}
        self.routing_rules: List[Dict[str, Any]] = []

    def register_agent(self, agent: Agent):
        """Register an agent."""
        self.agents[agent.name] = agent

    def add_routing_rule(self, condition: str, target_agent: str, priority: int = 0):
        """Add a routing rule."""
        self.routing_rules.append({
            "condition": condition,
            "target": target_agent,
            "priority": priority
        })

    async def route(self, message: str, context: Dict[str, Any]) -> Agent:
        """Route message to appropriate agent."""
        for rule in sorted(self.routing_rules, key=lambda x: x["priority"], reverse=True):
            if self._evaluate_condition(rule["condition"], message, context):
                return self.agents.get(rule["target"])

        # Default to first available agent
        return next(iter(self.agents.values()), None)

    async def execute(self, message: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute agent and return result."""
        agent = await self.route(message, context)
        if agent:
            result = await agent.handle(message, context)
            return {"agent": agent.name, "result": result}
        return {"error": "No agent available"}

    def _evaluate_condition(self, condition: str, message: str, context: Dict) -> bool:
        """Evaluate routing condition."""
        return condition.lower() in message.lower()
```

### 2.5 State Management (app/services/state.py)

```python
"""
State management service
Author: Cavin Otieno
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import threading

@dataclass
class Message:
    role: str
    content: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class SessionState:
    session_id: str
    messages: List[Message] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_activity: datetime = field(default_factory=datetime.utcnow)

class StateManager:
    """Manages session states."""

    def __init__(self):
        self._sessions: Dict[str, SessionState] = {}
        self._lock = threading.RLock()

    def create_session(self, session_id: str) -> SessionState:
        """Create a new session."""
        with self._lock:
            state = SessionState(session_id=session_id)
            self._sessions[session_id] = state
            return state

    def get_session(self, session_id: str) -> Optional[SessionState]:
        """Get session state."""
        return self._sessions.get(session_id)

    def add_message(self, session_id: str, role: str, content: str):
        """Add message to session."""
        with self._lock:
            if session_id not in self._sessions:
                self.create_session(session_id)
            self._sessions[session_id].messages.append(
                Message(role=role, content=content)
            )
            self._sessions[session_id].last_activity = datetime.utcnow()

    def update_context(self, session_id: str, key: str, value: Any):
        """Update session context."""
        with self._lock:
            if session_id in self._sessions:
                self._sessions[session_id].context[key] = value

    def delete_session(self, session_id: str):
        """Delete a session."""
        with self._lock:
            self._sessions.pop(session_id, None)

    def get_all_sessions(self) -> List[SessionState]:
        """Get all sessions."""
        return list(self._sessions.values())
```

---

## PART 3: PYTHON CLIENT SDK

### 3.1 Client Implementation (pybotchi_client/client.py)

```python
"""
PyBotchi Client - Main Client Class
Author: Cavin Otieno
"""

import os
import json
from typing import Optional, Dict, List, Any, Iterator
from pathlib import Path
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

class PyBotchiError(Exception):
    """Base exception."""
    pass

class AuthenticationError(PyBotchiError):
    """Authentication error."""
    pass

class RateLimitError(PyBotchiError):
    """Rate limit exceeded."""
    pass

class APIError(PyBotchiError):
    """API error."""
    pass

class FileUploadError(PyBotchiError):
    """File upload error."""
    pass

class PyBotchiClient:
    """
    Python client for PyBotchi API.
    Author: Cavin Otieno
    """

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        token: str = None,
        timeout: int = 30,
        max_retries: int = 3
    ):
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout

        self.session = requests.Session()
        retry_strategy = Retry(
            total=max_retries,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504]
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    def login(self) -> Dict[str, Any]:
        """Login and create a new session."""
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

    def chat(
        self,
        message: str,
        session_id: str = None,
        stream: bool = False
    ) -> Dict[str, Any]:
        """Send a chat message."""
        self._require_auth()
        session = session_id or self.token
        return self._request(
            "POST",
            f"/session/{session}/message",
            json={"content": message}
        )

    def upload_file(self, file_path: str, session_id: str = None) -> Dict[str, Any]:
        """Upload a file."""
        self._require_auth()
        path = Path(file_path)
        if not path.exists():
            raise FileUploadError(f"File not found: {file_path}")

        with open(path, "rb") as f:
            files = {"file": (path.name, f)}
            return self._request("POST", "/upload-file", files=files)

    def get_analytics(self) -> Dict[str, Any]:
        """Get global analytics."""
        return self._request("GET", "/analytics/global")

    def search(self, query: str, limit: int = 10) -> Dict[str, Any]:
        """Search conversations."""
        return self._request(
            "GET",
            "/search",
            params={"query": query, "limit": limit}
        )

    def export(self, format: str = "markdown", session_id: str = None) -> Dict[str, Any]:
        """Export conversation."""
        session = session_id or self.token
        return self._request(
            "GET",
            f"/session/{session}/export",
            params={"format": format}
        )

    def health_check(self) -> Dict[str, Any]:
        """Check API health."""
        return self._request("GET", "/health")

    def is_healthy(self) -> bool:
        """Check if API is healthy."""
        try:
            result = self.health_check()
            return result.get("status") == "healthy"
        except Exception:
            return False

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
        """Make an API request."""
        url = f"{self.base_url}{endpoint}"
        headers = self._get_headers()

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

            if response.status_code == 401:
                raise AuthenticationError()
            elif response.status_code == 429:
                raise RateLimitError("Rate limit exceeded")
            elif response.status_code >= 400:
                raise APIError(response.text, response.status_code)

            if response.text:
                return response.json()
            return {}

        except PyBotchiError:
            raise
        except Exception as e:
            raise APIError(str(e))

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.logout()
        return False

    def __repr__(self) -> str:
        auth_status = "authenticated" if self.token else "not authenticated"
        return f"PyBotchiClient(url={self.base_url}, {auth_status})"
```

---

## PART 4: CLI TOOL

### 4.1 CLI Implementation (cli/pybotchi_cli.py)

```python
#!/usr/bin/env python3
"""
PyBotchi CLI - Command-Line Interface
Author: Cavin Otieno
"""

import sys
import argparse
import os
from typing import Optional
from pybotchi_client import PyBotchiClient, PyBotchiError

BASE_URL = os.getenv("PYBOTCHI_BASE_URL", "http://localhost:8000")
client: Optional[PyBotchiClient] = None

def init_client() -> PyBotchiClient:
    """Initialize PyBotchi client."""
    global client
    if client is None:
        client = PyBotchiClient(BASE_URL)
    return client

def cmd_login(args):
    """Login command."""
    c = init_client()
    try:
        session = c.login()
        print(f"Logged in successfully!")
        print(f"Session ID: {session.get('session_id')}")
    except PyBotchiError as e:
        print(f"Login failed: {e}", file=sys.stderr)
        sys.exit(1)

def cmd_logout(args):
    """Logout command."""
    c = init_client()
    c.logout()
    print("Logged out successfully")

def cmd_chat(args):
    """Chat command."""
    c = init_client()
    try:
        response = c.chat(args.message)
        print(response.get("content", ""))
    except PyBotchiError as e:
        print(f"Chat failed: {e}", file=sys.stderr)
        sys.exit(1)

def cmd_upload(args):
    """Upload command."""
    c = init_client()
    for file_path in args.files:
        try:
            result = c.upload_file(file_path)
            print(f"Uploaded: {file_path} -> {result.get('file_id')}")
        except PyBotchiError as e:
            print(f"Upload failed for {file_path}: {e}", file=sys.stderr)

def cmd_analytics(args):
    """Analytics command."""
    c = init_client()
    try:
        data = c.get_analytics()
        print(data)
    except PyBotchiError as e:
        print(f"Analytics failed: {e}", file=sys.stderr)
        sys.exit(1)

def cmd_search(args):
    """Search command."""
    c = init_client()
    try:
        results = c.search(args.query, limit=args.limit)
        for r in results.get("results", []):
            print(f"- {r}")
    except PyBotchiError as e:
        print(f"Search failed: {e}", file=sys.stderr)
        sys.exit(1)

def cmd_export(args):
    """Export command."""
    c = init_client()
    try:
        data = c.export(format=args.format)
        if args.output:
            with open(args.output, "w") as f:
                f.write(data.get("content", ""))
            print(f"Exported to: {args.output}")
        else:
            print(data.get("content", ""))
    except PyBotchiError as e:
        print(f"Export failed: {e}", file=sys.stderr)
        sys.exit(1)

def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="PyBotchi CLI - AI Agent Orchestration CLI"
    )
    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # Login
    login_parser = subparsers.add_parser("login", help="Login to PyBotchi")

    # Logout
    logout_parser = subparsers.add_parser("logout", help="Logout from PyBotchi")

    # Chat
    chat_parser = subparsers.add_parser("chat", help="Send a chat message")
    chat_parser.add_argument("message", help="Message to send")

    # Upload
    upload_parser = subparsers.add_parser("upload", help="Upload files")
    upload_parser.add_argument("files", nargs="+", help="Files to upload")

    # Analytics
    analytics_parser = subparsers.add_parser("analytics", help="View analytics")

    # Search
    search_parser = subparsers.add_parser("search", help="Search conversations")
    search_parser.add_argument("query", help="Search query")
    search_parser.add_argument("--limit", type=int, default=10, help="Result limit")

    # Export
    export_parser = subparsers.add_parser("export", help="Export conversation")
    export_parser.add_argument("--format", default="markdown", help="Export format")
    export_parser.add_argument("--output", help="Output file")

    args = parser.parse_args()

    if args.command == "login":
        cmd_login(args)
    elif args.command == "logout":
        cmd_logout(args)
    elif args.command == "chat":
        cmd_chat(args)
    elif args.command == "upload":
        cmd_upload(args)
    elif args.command == "analytics":
        cmd_analytics(args)
    elif args.command == "search":
        cmd_search(args)
    elif args.command == "export":
        cmd_export(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
```

---

## PART 5: DEPLOYMENT CONFIGURATION

### 5.1 Railway Configuration (railway.json)

```json
{
  "$schema": "https://railway.app/schema.json",
  "build": {
    "builder": "NIXPACKS",
    "nixpacksPlan": {
      "phases": {
        "setup": {
          "nixPackages": ["python312", "pip"]
        },
        "install": {
          "commands": ["pip install -r requirements.txt"]
        }
      }
    }
  },
  "deploy": {
    "numReplicas": 1,
    "restartPolicyType": "ON_FAILURE",
    "healthCheckPath": "/health",
    "port": 8000
  }
}
```

### 5.2 Dockerfile

```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 5.3 Docker Compose (docker-compose.yml)

```yaml
version: '3.8'

services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - AZURE_OPENAI_ENDPOINT=${AZURE_OPENAI_ENDPOINT}
      - AZURE_OPENAI_KEY=${AZURE_OPENAI_KEY}
      - SECRET_KEY=${SECRET_KEY}
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
```

---

## PART 6: CI/CD WORKFLOWS

### 6.1 Main CI Pipeline (.github/workflows/ci.yml)

```yaml
name: CI/CD Pipeline
on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main, develop]

env:
  PYTHON_VERSION: '3.12'

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ env.PYTHON_VERSION }}
          cache: 'pip'
      - run: pip install ruff black
      - run: ruff check app/ tests/
      - run: black --check app/ tests/

  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ env.PYTHON_VERSION }}
          cache: 'pip'
      - run: pip install -r requirements.txt
      - run: pip install pytest pytest-asyncio pytest-cov
      - run: pytest tests/ -v --cov=app --cov-report=xml

  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ env.PYTHON_VERSION }}
      - run: pip install bandit safety
      - run: bandit -r app/
      - run: safety check --requirements=requirements.txt || true

  docker:
    runs-on: ubuntu-latest
    needs: [lint, test]
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    steps:
      - uses: actions/checkout@v4
      - uses: docker/setup-buildx-action@v3
      - name: Login to Docker Hub
        uses: docker/login-action@v3
        with:
          username: ${{ secrets.DOCKER_USERNAME }}
          password: ${{ secrets.DOCKER_TOKEN }}
      - name: Build and push
        uses: docker/build-push-action@v6
        with:
          context: .
          push: true
          tags: ${{ secrets.DOCKER_USERNAME }}/pybotchi-agent:latest
```

### 6.2 SDK Publish Workflow (.github/workflows/sdk-publish.yml)

```yaml
name: Publish SDK to PyPI
on:
  workflow_dispatch:
    inputs:
      version:
        description: 'Version to release'
        required: true
      environment:
        description: 'Target environment'
        required: true
        type: choice
        options:
          - testpypi
          - pypi

jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install build twine
      - run: cd pybotchi_client && python -m build
      - if: github.event.inputs.environment == 'testpypi'
        env:
          TWINE_USERNAME: __token__
          TWINE_PASSWORD: ${{ secrets.TEST_PYPI_TOKEN }}
        run: twine upload --repository testpypi dist/*
      - if: github.event.inputs.environment == 'pypi'
        env:
          TWINE_USERNAME: __token__
          TWINE_PASSWORD: ${{ secrets.PYPI_TOKEN }}
        run: twine upload dist/*
```

---

## PART 7: REQUIREMENTS AND SETUP

### 7.1 requirements.txt

```
fastapi>=0.100.0
uvicorn>=0.23.0
pydantic>=2.0.0
pydantic-settings>=2.0.0
python-jose[cryptography]>=3.3.0
python-multipart>=0.0.6
requests>=2.31.0
pydantic-extra-types>=2.0.0
redis>=4.6.0
```

### 7.2 setup.py (SDK Packaging)

```python
from setuptools import setup, find_packages

setup(
    name="pybotchi-client",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "requests>=2.31.0",
    ],
    python_requires=">=3.11",
    author="Cavin Otieno",
    author_email="cavin.otieno012@gmail.com",
    description="Python client for PyBotchi API",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    url="https://github.com/OumaCavin/pybotchi-docs",
)
```

---

## PART 8: ENVIRONMENT CONFIGURATION

### 8.1 .env.example

```env
# API Configuration
API_TITLE=PyBotchi
API_VERSION=1.0.0
DEBUG=false

# Azure OpenAI
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_KEY=your-api-key
AZURE_OPENAI_DEPLOYMENT=gpt-4
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# Security
SECRET_KEY=your-secret-key-change-in-production
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Rate Limiting
RATE_LIMIT_ENABLED=true
RATE_LIMIT_PER_MINUTE=60

# Cache
CACHE_ENABLED=true
CACHE_TTL_SECONDS=300

# Redis (optional)
REDIS_URL=redis://localhost:6379
```

---

## PART 9: EXECUTION INSTRUCTIONS

### 9.1 Setup Steps

1. **Clone/Create Project Structure**
   ```bash
   mkdir -p pybotchi/{app/{models,routers,services,middleware,utils},cli,pybotchi_client,tests,examples,docs,.github/workflows}
   ```

2. **Initialize Git**
   ```bash
   cd pybotchi
   git init
   git config user.name "OumaCavin"
   git config user.email "cavin.otieno012@gmail.com"
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Create Environment File**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

5. **Run Application**
   ```bash
   uvicorn app.main:app --reload
   ```

6. **Run Tests**
   ```bash
   pytest tests/ -v
   ```

7. **Install SDK**
   ```bash
   pip install -e ./pybotchi_client
   ```

8. **Use CLI**
   ```bash
   python cli/pybotchi_cli.py login
   python cli/pybotchi_cli.py chat "Hello!"
   ```

---

## PART 10: DEPLOYMENT INSTRUCTIONS

### 10.1 Railway Deployment

1. Connect GitHub repository to Railway
2. Add environment variables from .env
3. Deploy using railway.json configuration

### 10.2 Docker Deployment

```bash
docker build -t pybotchi .
docker run -p 8000:8000 --env-file .env pybotchi
```

### 10.3 PyPI Publishing

```bash
cd pybotchi_client
pip install build twine
python -m build
twine upload dist/*
```

---

## PART 11: GIT WORKFLOW

### 11.1 Remote Setup

```bash
git remote add origin https://github.com/OumaCavin/pybotchi-docs.git
```

### 11.2 Commit Convention

Use conventional commits:
- `feat(scope): description`
- `fix(scope): description`
- `docs(scope): description`
- `refactor(scope): description`
- `test(scope): description`

### 11.3 Push Commands

```bash
git add -A
git commit -m "feat(project): initial implementation"
git push origin main
```

---

## PART 12: DOCUMENTATION REQUIREMENTS

### 12.1 README.md

Include:
- Project title and description
- Quick start guide
- Installation instructions
- Usage examples
- API documentation links
- Contributing guidelines
- License information
- Author information

### 12.2 Architecture.md

Include:
- System architecture diagram
- Component descriptions
- Data flow
- Security considerations

### 12.3 Deployment.md

Include:
- Deployment options
- Environment configuration
- Monitoring setup
- Scaling considerations

---

## IMPORTANT NOTES FOR REPRODUCTION

1. **Author Attribution**: All code must be authored by "Cavin Otieno" (cavin.otieno012@gmail.com)

2. **No External References**: Do not reference this prompt or any external sources in code comments

3. **Complete Implementation**: Implement all features fully, not as stubs or placeholders

4. **Error Handling**: Include proper error handling throughout

5. **Type Hints**: Use Python type hints for all functions

6. **Documentation**: Include docstrings for all public methods and classes

7. **Testing**: Include basic tests for core functionality

8. **Git History**: Initialize fresh git repository with proper author configuration

9. **No Chinese Language**: All documentation must be in English

10. **Environment Variables**: Never commit actual secrets, use .env.example

---

## VERIFICATION CHECKLIST

After reproduction, verify:

- [ ] FastAPI application runs successfully
- [ ] Health endpoint responds correctly
- [ ] Session creation returns valid JWT
- [ ] Chat endpoint processes messages
- [ ] Python SDK installs and works
- [ ] CLI tool responds to commands
- [ ] Docker image builds successfully
- [ ] Railway configuration is valid
- [ ] GitHub Actions workflows are valid
- [ ] All documentation is complete
- [ ] No hardcoded secrets in code
- [ ] Author attribution is correct
- [ ] Code follows Python conventions

---

## CONTACT INFORMATION

- **Author**: Cavin Otieno
- **Email**: cavin.otieno012@gmail.com
- **GitHub**: https://github.com/OumaCavin

---

*This prompt document is part of the PyBotchi project.*
*Generated by Cavin Otieno*
