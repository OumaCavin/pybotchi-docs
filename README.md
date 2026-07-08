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
class AgentSessionContext(Context):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    websocket: Optional[Any] = None
    files: List[Any] = []
    full_response: Optional[str] = None
```

This provides:
- Type safety for all context fields
- IDE autocomplete support
- Clear documentation of data structure
- Proper handling of runtime-only types (WebSocket)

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
        self._file_stream = file_stream  # Internal state via __init__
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
├── .env.example             # Environment configuration template
├── requirements.txt          # Python dependencies
├── pyproject.toml           # Project metadata
└── README.md
```

---

## Prerequisites

- Python 3.12 or higher
- pip (Python package manager)
- Azure OpenAI account (for LLM functionality)

---

## Setup Instructions

### 1. Clone the Repository

```bash
git clone https://github.com/OumaCavin/pybotchi-state-routing-docs.git
cd pybotchi-state-routing-docs
```

### 2. Create Virtual Environment

```bash
# Create virtual environment
python3 -m venv .venv

# Activate virtual environment
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Or on Windows PowerShell
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

Create a `.env` file in the project root with your credentials:

```env
# Azure OpenAI Configuration
AZURE_OPENAI_API_KEY=your_azure_openai_api_key
AZURE_OPENAI_API_BASE=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT_NAME=your_deployment_name
AZURE_OPENAI_API_VERSION=2024-01-01

# JWT Configuration
JWT_SECRET_KEY=your_secure_random_secret_key_minimum_32_characters
```

**How to get Azure OpenAI credentials:**
1. Go to Azure Portal and create an Azure OpenAI resource
2. Deploy a model (e.g., gpt-4 or gpt-35-turbo)
3. Copy the endpoint, API key, and deployment name

**Generating a JWT secret:**
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### 5. Run the Server

```bash
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

The server will start at `http://localhost:8000`. You can access:
- API Documentation: `http://localhost:8000/docs` (Swagger UI)
- Alternative Documentation: `http://localhost:8000/redoc`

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

# List uploaded files
curl -X GET http://localhost:8000/session/$TOKEN/files \
  -H "Authorization: Bearer $TOKEN"
```

### WebSocket Client

```python
import websockets
import json
import asyncio

async def chat():
    uri = "ws://localhost:8000/ws/chat?token=YOUR_TOKEN"
    async with websockets.connect(uri) as ws:
        # Send message
        await ws.send(json.dumps({
            "message": "Explain the key concepts in this document"
        }))

        # Receive response
        async for msg in ws:
            data = json.loads(msg)
            if data["type"] == "token":
                print(data["content"], end="", flush=True)
            elif data["type"] == "done":
                print("\n[Response complete]")
                break
            elif data["type"] == "progress":
                print(f"\n[Progress: {data['progress']*100:.0f}%] {data['message']}")

asyncio.run(chat())
```

### Python Client Example

```python
import requests
import json

BASE_URL = "http://localhost:8000"

# Create session
response = requests.post(f"{BASE_URL}/create-session")
token = response.json()["token"]
headers = {"Authorization": f"Bearer {token}"}

# Chat
response = requests.post(
    f"{BASE_URL}/chat",
    headers=headers,
    json={"message": "What is machine learning?"}
)
print(response.json()["content"])
```

---

## Lifecycle Hooks

The system leverages PyBotchi's lifecycle hooks:

- **pre**: Execute before child actions (used for PDF processing, math solving)
- **child_selection**: Determine which actions to execute based on intent
- **post**: Execute after child actions complete

---

## Adding New Actions

To add a new action to the orchestrator:

1. Add a new nested class in `app/agent_orchestrator.py`:

```python
class MainOrchestrator(Action):

    class ImageAnalyzer(Action):
        """Use this tool when the user wants to analyze images."""

        async def pre(self, context: MyContext) -> ActionReturn:
            # Implementation here
            return ActionReturn.GO

    # Update child_selection to route to new action
    async def child_selection(self, context: MyContext):
        # Add routing logic for new action
        pass
```

2. The API layer requires NO changes.

---

## Troubleshooting

### Common Issues

**1. "JWT_SECRET_KEY is not set"**
- Ensure you have a `.env` file with the required environment variables

**2. "Azure OpenAI connection failed"**
- Verify your Azure OpenAI credentials are correct
- Check that the deployment name matches exactly

**3. Import errors**
- Ensure the virtual environment is activated
- Run `pip install -r requirements.txt` again

**4. WebSocket connection refused**
- Make sure the server is running
- Check that no other process is using port 8000

### Debug Mode

Run with verbose output:

```bash
uvicorn app:app --host 0.0.0.0 --port 8000 --reload --log-level debug
```

---

## Development

### Running Tests

```bash
# Install dev dependencies
pip install pytest pytest-asyncio

# Run tests
pytest
```

### Code Style

```bash
# Format code
pip install black ruff
black app/
ruff check app/
```

---

## License

Apache 2.0
