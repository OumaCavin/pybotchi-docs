# PyBotchi Intent-Based Agent

An intent-based AI agent orchestrator built on PyBotchi with JWT-based authentication for secure session isolation and autonomous tool-calling capabilities.

Author: Cavin Otieno
Email: cavin.otieno012@gmail.com

---

## Project Overview

This project implements an Agentic Orchestration Pattern where the LLM autonomously identifies user intent and routes tasks to specialized actions. The system supports:

- **PDF Processing**: Upload and extract text from PDF documents
- **Math Solving**: Solve mathematical problems with step-by-step explanations
- **General Chat**: Conversational interactions grounded in uploaded documents

## Architecture

The system is built on PyBotchi's core concepts:

- **Action**: The central agent with defined lifecycle
- **Context**: Universal container for conversational state
- **LLM**: Singleton client for model connections

### Key Design Decisions

#### 1. Extended Context Pattern

Instead of using metadata as a "junk drawer" for unstructured data, we extend the Context class with formal, typed properties:

```python
class MyContext(Context):
    websocket: Optional[WebSocket] = None
    files: List[ExtractedPDFData] = []
    full_response: Optional[str] = None
```

This provides:
- Type safety for all context fields
- IDE autocomplete support
- Clear documentation of data structure

#### 2. Intent-Based Routing

The MainOrchestrator acts as an active router that evaluates incoming requests and dynamically dispatches them to appropriate child actions:

```python
async def child_selection(self, context: MyContext):
    user_message = get_last_user_message(context)

    if is_math_question(user_message):
        return [self.MathSolver]
    elif is_pdf_request(user_message):
        return [self.PDFProcessor]

    return [self.StreamingChat]
```

#### 3. Automatic History Management

User messages are automatically added to the conversation history by PyBotchi's framework. Actions should not manually call `context.add_message()` - the framework handles history injection.

#### 4. Proper PrivateAttr Usage

PrivateAttr is used for truly internal state that should not be serialized:

```python
class PDFProcessor(Action):
    def __init__(self, file_stream: BytesIO = None, **data):
        super().__init__(**data)
        self._file_stream = file_stream  # Not serialized by Pydantic
```

---

## Project Structure

```
pybotchi-agent/
├── app/
│   ├── __init__.py           # FastAPI application with endpoints
│   ├── agent_orchestrator.py # Intent routing and action definitions
│   ├── context.py            # Extended MyContext class
│   ├── processor.py          # PDF extraction logic
│   └── schemas.py            # Pydantic request/response models
├── docs/                     # Documentation assets
├── .env                      # Environment configuration
├── requirements.txt          # Python dependencies
├── pyproject.toml           # Project metadata
└── README.md
```

---

## API Endpoints

| Endpoint | Method | Description | Auth Required |
|----------|--------|-------------|---------------|
| `/create-session` | POST | Create new session and get JWT | No |
| `/chat` | POST | REST chat interaction | Bearer Token |
| `/upload-pdf` | POST | Upload and process PDF | Bearer Token |
| `/ws/chat` | WS | Real-time streaming chat | Query Token |
| `/session/{id}/files` | GET | List uploaded files | Bearer Token |
| `/health` | GET | Health check | No |

### Authentication Flow

1. Call `POST /create-session` to receive a JWT token
2. Include the token in subsequent requests:
   - REST: `Authorization: Bearer <token>`
   - WebSocket: `?token=<token>`
3. The session maintains conversation history and uploaded documents

---

## Supported Intents

### PDF Processing

Triggered by keywords: `pdf`, `upload`, `file`, `document`, `extract`, `page`

The system extracts text from uploaded PDFs and stores it in context for grounding responses.

### Math Solving

Triggered by keywords: `calculate`, `solve`, `math`, `equation`, arithmetic operators

The system solves mathematical problems and provides step-by-step explanations.

### General Chat

Default handler for all other requests. Responses are grounded in any uploaded documents.

---

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file with:

```env
AZURE_OPENAI_API_KEY=your_api_key
AZURE_OPENAI_API_BASE=your_endpoint
AZURE_OPENAI_DEPLOYMENT_NAME=your_deployment
AZURE_OPENAI_API_VERSION=2024-01-01
JWT_SECRET_KEY=your_secret_key
```

### 3. Run the Server

```bash
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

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
  -d '{"message": "What is 2 + 2?"}'

# Upload PDF
curl -X POST http://localhost:8000/upload-pdf \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@document.pdf"
```

### WebSocket

```python
import websockets
import json

async def chat():
    uri = "ws://localhost:8000/ws/chat?token=YOUR_TOKEN"
    async with websockets.connect(uri) as ws:
        await ws.send(json.dumps({"message": "Explain this document"}))
        async for msg in ws:
            data = json.loads(msg)
            if data["type"] == "token":
                print(data["content"], end="")
            elif data["type"] == "done":
                break
```

---

## Lifecycle Hooks

The system leverages PyBotchi's lifecycle hooks:

- **pre**: Execute before child actions (used for PDF processing, math solving)
- **child_selection**: Determine which actions to execute based on intent
- **post**: Execute after child actions complete

---

## License

Apache 2.0
