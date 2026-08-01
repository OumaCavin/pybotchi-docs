# PyBotchi Intent-Based Agent

[![CI/CD](https://github.com/OumaCavin/pybotchi-state-routing-docs/actions/workflows/ci.yml/badge.svg)](https://github.com/OumaCavin/pybotchi-state-routing-docs/actions)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.12+-3776ab?logo=python&logoColor=ffd43b)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![Azure OpenAI](https://img.shields.io/badge/Azure%20OpenAI-GPT--4-0078d4?logo=microsoft-azure)](https://azure.microsoft.com/en-us/products/cognitive-services/openai-service/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ed?logo=docker)](https://www.docker.com/)
[![Redis](https://img.shields.io/badge/Redis-Ready-dc382c?logo=redis&logoColor=ffffff)](https://redis.io/)
[![CLI](https://img.shields.io/badge/CLI-Ready-e34f26?logo=gnu-bash)](cli/pybotchi_cli.py)
[![SDK](https://img.shields.io/badge/SDK-PyPI-4B8BBE?logo=pypi)](https://pypi.org/project/pybotchi-client/)

An intent-based AI agent orchestrator built on PyBotchi with JWT-based authentication for secure session isolation and autonomous tool-calling capabilities.

**Author:** Cavin Otieno
**Email:** cavin.otieno012@gmail.com

---

## Project Overview

This project implements an Agentic Orchestration Pattern where the LLM autonomously identifies user intent and routes tasks to specialized actions. The system supports:

- **PDF Processing**: Upload and extract text from PDF documents
- **Multi-Format Files**: Word, Excel, CSV, and plain text files
- **Math Solving**: Solve mathematical problems with step-by-step explanations
- **General Chat**: Conversational interactions grounded in uploaded documents
- **Usage Analytics**: Track tokens, requests, and performance metrics
- **Conversation Search**: Full-text search across conversation history
- **Response Caching**: Reduce API calls with intelligent caching

## Features

| Feature | Description |
|---------|-------------|
| **LLM-Based Routing** | Semantic intent classification using Azure OpenAI |
| **Multi-Format Support** | PDF, Word, Excel, CSV, plain text |
| **WebSocket Streaming** | Real-time streaming responses |
| **JWT Authentication** | Secure session isolation |
| **Usage Analytics** | Track tokens, response times, errors |
| **Conversation Export** | Export as Markdown, JSON, HTML |
| **Full-Text Search** | Search across all conversations |
| **Response Caching** | LRU cache with TTL |
| **Rate Limiting** | Sliding window rate limiting |
| **Structured Logging** | JSON logs for monitoring |

---

## Architecture

The system is built on PyBotchi's core concepts:

- **Action**: The central agent with defined lifecycle
- **Context**: Universal container for conversational state
- **LLM**: Singleton client for model connections

### Key Design Decisions

#### 1. Extended Context Pattern

Instead of using metadata as a "junk drawer" for unstructured data, we extend the Context class with formal, typed properties:

```python
class AgentSessionContext(Context):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    websocket: Optional[Any] = None
    files: List[Any] = []
    full_response: Optional[str] = None
```

#### 2. Intent-Based Routing

The MainOrchestrator uses LLM-based semantic routing to dynamically dispatch requests to appropriate child actions.

#### 3. Automatic History Management

User messages are automatically added to the conversation history by PyBotchi's framework.

---

## Project Structure

```
pybotchi-agent/
├── app/
│   ├── __init__.py              # FastAPI application with all endpoints
│   ├── agent_orchestrator.py    # Intent routing and action definitions
│   ├── context.py              # Extended Context class
│   ├── schemas.py              # Pydantic request/response models
│   ├── analytics.py           # Usage analytics module
│   ├── cache.py               # Response caching module
│   ├── export.py              # Conversation export module
│   ├── file_processor.py      # Multi-format file processor
│   ├── search.py              # Full-text search module
│   └── logging_config.py      # Structured logging
├── tests/                      # Unit tests
├── .github/workflows/          # CI/CD pipelines
├── docs/                      # Documentation
├── .env.example               # Environment template
├── Dockerfile                 # Docker configuration
├── docker-compose.yml         # Docker Compose
├── DEPLOYMENT.md             # Deployment guide
└── README.md
```

---

## Prerequisites

- Python 3.11+ (3.12 recommended)
- pip (Python package manager)
- Azure OpenAI account (for LLM functionality)
- Docker (optional, for containerized deployment)

---

## Quick Start

### 1. Clone and Setup

```bash
git clone https://github.com/OumaCavin/pybotchi-state-routing-docs.git
cd pybotchi-state-routing-docs
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your Azure OpenAI credentials
```

Required variables:
- `AZURE_OPENAI_API_KEY`
- `AZURE_OPENAI_API_BASE`
- `AZURE_OPENAI_DEPLOYMENT_NAME`
- `AZURE_OPENAI_API_VERSION`
- `JWT_SECRET_KEY`

### 3. Run the Server

```bash
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

Access the API at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

---

## API Endpoints

### Core Endpoints

| Endpoint | Method | Description | Auth |
|----------|--------|-------------|------|
| `/create-session` | POST | Create new session and get JWT | No |
| `/chat` | POST | REST chat interaction | Bearer |
| `/upload-pdf` | POST | Upload and process PDF | Bearer |
| `/upload-file` | POST | Upload any supported file | Bearer |
| `/ws/chat` | WS | Real-time streaming chat | Query |
| `/health` | GET | Health check | No |

### Analytics Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/analytics/global` | GET | Global usage statistics |
| `/analytics/session/{id}` | GET | Session-specific stats |
| `/analytics/metrics` | GET | Recent metrics |

### Search & Export Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/search` | POST | Search conversations |
| `/search/index-session` | POST | Index session for search |
| `/session/{id}/export` | GET | Export conversation |

### Cache Management Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/cache/stats` | GET | Cache statistics |
| `/cache/clear` | POST | Clear all cache |
| `/cache/cleanup` | POST | Remove expired entries |

### Session Management Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/session/{id}` | DELETE | Delete a session |
| `/session/{id}/files` | GET | List uploaded files |

---

## Usage Examples

### REST API

```bash
# Create session
TOKEN=$(curl -X POST http://localhost:8000/create-session | jq -r '.token')

# Chat
curl -X POST http://localhost:8000/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "What is machine learning?"}'

# Upload PDF
curl -X POST http://localhost:8000/upload-pdf \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@document.pdf"

# Upload Word/Excel/CSV
curl -X POST http://localhost:8000/upload-file \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@spreadsheet.xlsx"

# Search conversations
curl -X POST "http://localhost:8000/search?query=machine" \
  -H "Authorization: Bearer $TOKEN"

# Export conversation
curl -X GET "http://localhost:8000/session/$TOKEN/export?format=markdown" \
  -H "Authorization: Bearer $TOKEN" -o conversation.md

# Get analytics
curl -X GET http://localhost:8000/analytics/global

# Get cache stats
curl -X GET http://localhost:8000/cache/stats
```

### WebSocket Streaming

```python
import websockets
import json
import asyncio

async def chat():
    uri = "ws://localhost:8000/ws/chat?token=YOUR_TOKEN"
    async with websockets.connect(uri) as ws:
        await ws.send(json.dumps({"message": "Hello"}))
        async for msg in ws:
            data = json.loads(msg)
            if data["type"] == "token":
                print(data["content"], end="", flush=True)
            elif data["type"] == "done":
                break
            elif data["type"] == "progress":
                print(f"\n[{data['progress']*100:.0f}%] {data['message']}")

asyncio.run(chat())
```

### Python Client

```python
import requests

BASE_URL = "http://localhost:8000"

# Create session
response = requests.post(f"{BASE_URL}/create-session")
token = response.json()["token"]
headers = {"Authorization": f"Bearer {token}"}

# Chat
response = requests.post(
    f"{BASE_URL}/chat",
    headers=headers,
    json={"message": "What is Python?"}
)
print(response.json()["content"])

# Upload file
with open("document.pdf", "rb") as f:
    files = {"file": f}
    response = requests.post(
        f"{BASE_URL}/upload-pdf",
        headers=headers,
        files=files
    )
print(response.json())
```

---

## Supported File Formats

| Format | Extension | Processing |
|--------|-----------|------------|
| PDF | .pdf | Text extraction |
| Word | .docx | Paragraphs + tables |
| Excel | .xlsx, .xls | All sheets |
| CSV | .csv | Tabular data |
| Text | .txt, .md, .json | Plain text |

---

## Configuration Options

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `JWT_SECRET_KEY` | (required) | JWT signing key (min 32 chars) |
| `SESSION_EXPIRY_HOURS` | 24 | Session expiration time |
| `SESSION_CLEANUP_INTERVAL_SECONDS` | 3600 | Cleanup interval |
| `RATE_LIMIT_WINDOW_SECONDS` | 60 | Rate limit window |
| `RATE_LIMIT_MAX_REQUESTS` | 30 | Max requests per window |
| `MAX_FILE_SIZE_MB` | 10 | Max upload size |

---

## Development

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio pytest-cov

# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=app --cov-report=html
```

### Code Quality

```bash
# Format code
pip install black ruff
black app/ tests/
ruff check app/ tests/ --fix
```

### Docker Deployment

```bash
# Build image
docker build -t pybotchi-agent .

# Run container
docker run -d -p 8000:8000 --env-file .env pybotchi-agent

# Or use Docker Compose
docker-compose up -d
```

---

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for detailed deployment instructions covering:

- Local development
- Docker and Docker Compose
- Cloud platforms (AWS, GCP, Azure, Heroku, Railway, Render)
- Production checklist
- Monitoring and troubleshooting

---

## License

Apache 2.0
