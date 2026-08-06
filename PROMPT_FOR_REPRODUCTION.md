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
- **Monitoring**: Prometheus metrics, Grafana dashboards
- **Deployment**: Docker, Railway, cloud-native

### Project Identity

- **Project Name**: PyBotchi
- **Author**: Cavin Otieno
- **Email**: cavin.otieno012@gmail.com
- **GitHub**: https://github.com/OumaCavin/pybotchi-docs
- **Description**: AI Agent Orchestration Framework with state management and intelligent routing

---

## PART 1: COMPLETE PROJECT STRUCTURE

### Directory Structure to Create

```
pybotchi-docs/
├── app/                           # Main application module
│   ├── __init__.py               # FastAPI application entry point (27KB)
│   ├── agent_orchestrator.py     # Agent orchestration logic
│   ├── analytics.py              # Analytics endpoints
│   ├── api_keys.py               # API key management
│   ├── batch_processing.py       # Batch processing functionality
│   ├── cache.py                  # Caching service
│   ├── context.py                # Context management
│   ├── distributed_rate_limiter.py # Distributed rate limiting
│   ├── export.py                 # Export functionality
│   ├── file_processor.py         # File processing
│   ├── logging_config.py         # Logging configuration
│   ├── processor.py              # Message processor
│   ├── schemas.py                # Pydantic schemas
│   ├── search.py                 # Search functionality
│   ├── security.py               # Security utilities
│   ├── user_management.py        # User management
│   └── webhooks.py               # Webhook handlers
├── cli/
│   └── pybotchi_cli.py           # Command-line interface
├── pybotchi_client/              # Python SDK package
│   ├── __init__.py              # Package initialization
│   ├── client.py                # Main SDK client
│   ├── exceptions.py             # Custom exceptions
│   ├── SDK_GUIDE.md            # SDK documentation
│   └── CLI_GUIDE.md            # CLI documentation
├── tests/                        # Test suite
│   ├── __init__.py
│   ├── load_test.py            # Load testing
│   ├── test_analytics.py
│   ├── test_cache.py
│   ├── test_export.py
│   ├── test_file_processor.py
│   ├── test_integration.py
│   ├── test_rate_limiting.py
│   ├── test_search.py
│   └── test_session_management.py
├── examples/                     # Usage examples
│   ├── simple_state_example.py
│   ├── routing_example.py
│   ├── lifecycle_hooks_example.py
│   ├── nested_architecture_example.py
│   └── concurrent_execution_example.py
├── docs/                         # Documentation
│   ├── lifecycle-hooks.md
│   ├── routing.md
│   ├── state-management.md
│   └── SESSION_DOCUMENTATION.md
├── grafana/                      # Monitoring
│   └── dashboard.json           # Grafana dashboard
├── prometheus/                   # Prometheus config
│   └── prometheus.yml          # Prometheus configuration
├── .github/
│   └── workflows/
│       ├── ci.yml              # Main CI/CD pipeline
│       ├── test.yml           # Test coverage
│       ├── documentation.yml   # Documentation workflow
│       ├── sdk-publish.yml    # PyPI publishing
│       ├── cli-release.yml    # CLI releases
│       └── deploy-railway.yml # Railway deployment
├── .dockerignore
├── .env.example
├── .gitignore
├── ARCHITECTURE.md             # Architecture documentation
├── CONTRIBUTING.md              # Contribution guidelines
├── DEPLOYMENT.md               # Deployment guide
├── EXAMPLES.md                 # Examples index
├── FAILURE_POINTS.md           # Failure points documentation
├── Dockerfile                   # Docker image
├── docker-compose.yml           # Docker compose
├── pyproject.toml              # Python project config
├── pytest.ini                  # Pytest configuration
├── railway.json                # Railway config
├── README.md                   # Main documentation
├── requirements.txt             # Python dependencies
└── setup.py                   # SDK packaging
```

---

## PART 2: APP MODULE IMPLEMENTATION

### 2.1 Main Application (app/__init__.py)

The main application file should contain:
- FastAPI app initialization
- CORS middleware
- Rate limiting middleware
- All route registrations
- Health check endpoint
- Root endpoint
- Session management
- Chat endpoints
- Analytics endpoints
- Search endpoints
- Export endpoints
- File upload endpoints
- Cache management endpoints

### 2.2 Agent Orchestrator (app/agent_orchestrator.py)

Implement a comprehensive agent orchestration system with:
- Agent base class and implementations
- Agent registry
- State management integration
- Routing logic
- Lifecycle hooks (pre, post, on_error, fallback, commit_context)
- Nested agent hierarchies
- Concurrent execution support
- Agent role definitions (COORDINATOR, SPECIALIST, FALLBACK)

### 2.3 Security (app/security.py)

Implement security features:
- JWT token generation and validation
- Password hashing (bcrypt)
- API key management
- CORS configuration
- Security headers
- Input validation
- SQL injection prevention
- XSS protection header middleware

### 2.4 Rate Limiting (app/distributed_rate_limiter.py)

Implement distributed rate limiting:
- Redis-based rate limiting
- Per-user rate limits
- Per-endpoint rate limits
- Global rate limits
- Rate limit middleware
- Configurable limits
- Rate limit exceeded responses

### 2.5 Caching (app/cache.py)

Implement caching system:
- In-memory cache with TTL
- Cache key generation
- Cache invalidation
- Response caching
- Configurable TTL
- Cache statistics
- Cache cleanup

### 2.6 API Keys (app/api_keys.py)

Implement API key management:
- API key generation
- API key validation
- API key scopes
- API key expiration
- Key rotation support
- Usage tracking

### 2.7 Batch Processing (app/batch_processing.py)

Implement batch processing:
- Batch message processing
- Batch file upload
- Batch export
- Parallel processing
- Progress tracking
- Error handling
- Result aggregation

### 2.8 Webhooks (app/webhooks.py)

Implement webhook system:
- Webhook registration
- Webhook delivery
- Webhook retry logic
- Webhook signatures
- Event types
- Payload formatting

### 2.9 User Management (app/user_management.py)

Implement user management:
- User registration
- User authentication
- User profile management
- Session management
- Role-based access control

### 2.10 Analytics (app/analytics.py)

Implement analytics:
- Global analytics endpoint
- Session analytics
- User analytics
- Message analytics
- Usage statistics
- Performance metrics

### 2.11 Search (app/search.py)

Implement search functionality:
- Full-text search
- Session search
- Message search
- Search indexing
- Search ranking
- Result pagination

### 2.12 Export (app/export.py)

Implement export functionality:
- Export to Markdown
- Export to JSON
- Export to HTML
- Export to plain text
- Export to PDF
- Session history export

### 2.13 File Processor (app/file_processor.py)

Implement file processing:
- File upload handling
- File type detection
- File validation
- File storage
- File retrieval
- File metadata extraction

### 2.14 Context (app/context.py)

Implement context management:
- Context creation
- Context updates
- Context state management
- Context persistence
- Context sharing between agents

### 2.15 Logging Config (app/logging_config.py)

Implement logging configuration:
- Structured logging
- Log levels
- Log formatting
- Log handlers
- Request logging
- Error logging

### 2.16 Schemas (app/schemas.py)

Implement Pydantic schemas for:
- User schemas
- Session schemas
- Message schemas
- Analytics schemas
- Export schemas
- API key schemas

---

## PART 3: PYTHON CLIENT SDK

### 3.1 SDK Client (pybotchi_client/client.py)

Implement full SDK client with:
- Base URL configuration
- Token management
- Automatic retry logic
- Request/response handling
- Error handling
- Timeout configuration
- Session management
- All API endpoints

### 3.2 Exceptions (pybotchi_client/exceptions.py)

Implement custom exceptions:
- PyBotchiError (base)
- AuthenticationError
- RateLimitError
- APIError
- FileUploadError
- SessionError

### 3.3 Documentation

Create comprehensive documentation:
- SDK_GUIDE.md with full API reference
- CLI_GUIDE.md with all commands
- README.md with quick start

---

## PART 4: CLI TOOL

### 4.1 CLI Implementation (cli/pybotchi_cli.py)

Implement CLI with commands:
- login - Authenticate and create session
- logout - End current session
- chat - Send messages
- upload - Upload files
- analytics - View analytics
- search - Search conversations
- export - Export conversations
- cache - Cache management
- config - Configuration management
- status - Show current status

### 4.2 Features

- Config file support
- Environment variable configuration
- Colored output
- JSON/YAML/table output formats
- Interactive mode
- Batch operations

---

## PART 5: TEST SUITE

### 5.1 Test Files

Create comprehensive tests:
- test_session_management.py - Session CRUD operations
- test_analytics.py - Analytics endpoints
- test_cache.py - Cache functionality
- test_export.py - Export functionality
- test_file_processor.py - File processing
- test_integration.py - Integration tests
- test_rate_limiting.py - Rate limit tests
- test_search.py - Search functionality
- load_test.py - Load testing

### 5.2 Test Configuration (pytest.ini)

```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
asyncio_mode = auto
```

---

## PART 6: EXAMPLES

### 6.1 Example Files

Create working examples:
- simple_state_example.py - Basic state management
- routing_example.py - Routing patterns
- lifecycle_hooks_example.py - Lifecycle hooks usage
- nested_architecture_example.py - Hierarchical agents
- concurrent_execution_example.py - Parallel execution

---

## PART 7: DOCUMENTATION

### 7.1 Main Documentation Files

Create comprehensive documentation:
- README.md - Project overview, installation, quick start
- ARCHITECTURE.md - System architecture, components, data flow
- DEPLOYMENT.md - Deployment options, configuration, scaling
- FAILURE_POINTS.md - Known failure points, mitigations
- CONTRIBUTING.md - Contribution guidelines
- EXAMPLES.md - Examples index and descriptions

### 7.2 Technical Documentation (docs/)

Create technical guides:
- docs/state-management.md - State management guide
- docs/routing.md - Routing system documentation
- docs/lifecycle-hooks.md - Lifecycle hooks reference
- docs/SESSION_DOCUMENTATION.md - Session handling

---

## PART 8: MONITORING

### 8.1 Prometheus Configuration (prometheus/prometheus.yml)

```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: 'pybotchi'
    static_configs:
      - targets: ['localhost:8000']
```

### 8.2 Grafana Dashboard (grafana/dashboard.json)

Create comprehensive dashboard with:
- Request rate panels
- Response time panels
- Error rate panels
- Cache hit rate
- Rate limit status
- User activity
- Session statistics
- System metrics

---

## PART 9: CI/CD WORKFLOWS

### 9.1 Main CI Pipeline (.github/workflows/ci.yml)

Implement full CI pipeline:
- Lint with ruff and black
- Type checking
- Unit tests with pytest
- Coverage reporting
- Security scanning (bandit, safety)
- Docker image build
- Image push to registry
- Staging deployment
- Release creation

### 9.2 Test Coverage Workflow (.github/workflows/test.yml)

- Scheduled weekly coverage
- HTML report generation
- Artifact upload

### 9.3 SDK Publish Workflow (.github/workflows/sdk-publish.yml)

- TestPyPI publishing
- Production PyPI publishing
- GitHub release creation
- Documentation deployment

### 9.4 CLI Release Workflow (.github/workflows/cli-release.yml)

- Build standalone executable
- Create GitHub release with binaries

### 9.5 Railway Deployment (.github/workflows/deploy-railway.yml)

- Railway CLI setup
- Project linking
- Deployment execution
- Health check verification

---

## PART 10: DEPLOYMENT CONFIGURATION

### 10.1 Railway (railway.json)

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

### 10.2 Docker (Dockerfile)

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 10.3 Docker Compose (docker-compose.yml)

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
```

---

## PART 11: CONFIGURATION FILES

### 11.1 requirements.txt

```
fastapi>=0.100.0
uvicorn>=0.23.0
pydantic>=2.0.0
pydantic-settings>=2.0.0
python-jose[cryptography]>=3.3.0
python-multipart>=0.0.6
requests>=2.31.0
redis>=4.6.0
bcrypt>=4.0.0
```

### 11.2 pyproject.toml

```toml
[build-system]
requires = ["setuptools>=45", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "pybotchi"
version = "1.0.0"
description = "AI Agent Orchestration Framework"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.100.0",
    "uvicorn>=0.23.0",
    "pydantic>=2.0.0",
]
```

### 11.3 .env.example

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

# Redis
REDIS_URL=redis://localhost:6379
```

### 11.4 .dockerignore

```
__pycache__
*.pyc
*.pyo
*.pyd
.Python
*.so
*.egg
*.egg-info
dist
build
.env
.venv
venv/
```

### 11.5 .gitignore

```
__pycache__/
*.py[cod]
*$py.class
.env
.venv
venv/
*.log
.pytest_cache/
.coverage
htmlcov/
dist/
build/
*.egg-info/
```

---

## PART 12: IMPLEMENTATION PRIORITIES

### Priority 1: Core Application
1. Create directory structure
2. Implement app/__init__.py (main FastAPI app)
3. Implement schemas.py
4. Implement security.py
5. Implement agent_orchestrator.py
6. Test core functionality

### Priority 2: API Features
1. Implement caching
2. Implement rate limiting
3. Implement analytics
4. Implement search
5. Implement export
6. Implement file processing

### Priority 3: Advanced Features
1. Implement batch processing
2. Implement webhooks
3. Implement API keys
4. Implement user management
5. Implement context management

### Priority 4: SDK and CLI
1. Implement Python SDK
2. Implement CLI tool
3. Create documentation
4. Create examples

### Priority 5: Testing and Deployment
1. Write unit tests
2. Write integration tests
3. Configure CI/CD
4. Set up monitoring
5. Create deployment configs

---

## PART 13: VERIFICATION CHECKLIST

After reproduction, verify:

### Core Application
- [ ] FastAPI app starts successfully
- [ ] Health endpoint responds correctly
- [ ] Session creation returns valid JWT
- [ ] Chat endpoint processes messages
- [ ] Rate limiting works correctly
- [ ] Caching functions properly

### API Endpoints
- [ ] Analytics endpoints return data
- [ ] Search returns results
- [ ] Export generates correct formats
- [ ] File upload works
- [ ] Webhooks fire correctly

### SDK and CLI
- [ ] Python SDK installs via pip
- [ ] SDK client connects to API
- [ ] CLI commands work
- [ ] Authentication flows correctly

### Testing
- [ ] All unit tests pass
- [ ] Integration tests pass
- [ ] Load tests complete
- [ ] Code coverage is adequate

### Deployment
- [ ] Docker image builds
- [ ] Railway deployment works
- [ ] Environment variables configure correctly
- [ ] Monitoring dashboards display data

### Documentation
- [ ] README is complete
- [ ] Architecture docs are accurate
- [ ] Examples are runnable
- [ ] API reference is comprehensive

---

## PART 14: ENVIRONMENT SETUP

### 14.1 Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
.\venv\Scripts\activate   # Windows
pip install -r requirements.txt
```

### 14.2 Development Setup

```bash
# Clone repository
git clone https://github.com/OumaCavin/pybotchi-docs.git
cd pybotchi-docs

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install development dependencies
pip install pytest pytest-asyncio pytest-cov ruff black bandit

# Copy environment file
cp .env.example .env

# Run application
uvicorn app:app --reload
```

### 14.3 Git Configuration

```bash
git init
git config user.name "OumaCavin"
git config user.email "cavin.otieno012@gmail.com"
```

---

## PART 15: COMMIT CONVENTIONS

Use conventional commits:

```
feat(scope): add new feature
fix(scope): fix bug
docs(scope): update documentation
refactor(scope): code refactoring
test(scope): add or update tests
perf(scope): performance improvements
ci(scope): CI/CD changes
deploy(scope): deployment changes
```

Examples:
```
feat(auth): add JWT authentication
fix(session): resolve token expiration issue
docs(api): update endpoint documentation
refactor(cache): improve caching strategy
test(analytics): add analytics tests
ci(github): add GitHub Actions workflow
```

---

## PART 16: GIT WORKFLOW

### 16.1 Remote Setup

```bash
git remote add origin https://github.com/OumaCavin/pybotchi-docs.git
```

### 16.2 Push Commands

```bash
git add -A
git commit -m "feat(project): initial implementation"
git push -u origin main
```

### 16.3 Branch Strategy

- main: Production-ready code
- develop: Development work
- feature/*: New features
- fix/*: Bug fixes
- docs/*: Documentation updates

---

## IMPORTANT NOTES

1. **Author Attribution**: All code must be authored by "Cavin Otieno" (cavin.otieno012@gmail.com)

2. **No External References**: Do not reference this prompt or any external sources in code

3. **Complete Implementation**: Implement all features fully, not as stubs

4. **Error Handling**: Include proper error handling throughout

5. **Type Hints**: Use Python type hints for all functions

6. **Documentation**: Include docstrings for all public methods

7. **Testing**: Include comprehensive tests

8. **Security**: Follow security best practices

9. **No Chinese Language**: All documentation in English only

10. **No Hardcoded Secrets**: Use environment variables

---

## CONTACT INFORMATION

- **Author**: Cavin Otieno
- **Email**: cavin.otieno012@gmail.com
- **GitHub**: https://github.com/OumaCavin

---

## FILES SUMMARY

### Application Files (17)
- app/__init__.py - Main FastAPI application
- app/agent_orchestrator.py - Agent orchestration
- app/analytics.py - Analytics endpoints
- app/api_keys.py - API key management
- app/batch_processing.py - Batch processing
- app/cache.py - Caching service
- app/context.py - Context management
- app/distributed_rate_limiter.py - Rate limiting
- app/export.py - Export functionality
- app/file_processor.py - File processing
- app/logging_config.py - Logging setup
- app/processor.py - Message processor
- app/schemas.py - Pydantic schemas
- app/search.py - Search functionality
- app/security.py - Security utilities
- app/user_management.py - User management
- app/webhooks.py - Webhook handlers

### SDK Files (4)
- pybotchi_client/__init__.py
- pybotchi_client/client.py
- pybotchi_client/exceptions.py
- pybotchi_client/SDK_GUIDE.md
- pybotchi_client/CLI_GUIDE.md

### CLI Files (1)
- cli/pybotchi_cli.py

### Test Files (10)
- tests/__init__.py
- tests/load_test.py
- tests/test_analytics.py
- tests/test_cache.py
- tests/test_export.py
- tests/test_file_processor.py
- tests/test_integration.py
- tests/test_rate_limiting.py
- tests/test_search.py
- tests/test_session_management.py

### Example Files (5)
- examples/simple_state_example.py
- examples/routing_example.py
- examples/lifecycle_hooks_example.py
- examples/nested_architecture_example.py
- examples/concurrent_execution_example.py

### Documentation Files (9)
- README.md
- ARCHITECTURE.md
- DEPLOYMENT.md
- FAILURE_POINTS.md
- CONTRIBUTING.md
- EXAMPLES.md
- docs/lifecycle-hooks.md
- docs/routing.md
- docs/state-management.md
- docs/SESSION_DOCUMENTATION.md

### Configuration Files (10)
- .dockerignore
- .env.example
- .gitignore
- Dockerfile
- docker-compose.yml
- pyproject.toml
- pytest.ini
- railway.json
- requirements.txt
- setup.py

### CI/CD Files (6)
- .github/workflows/ci.yml
- .github/workflows/test.yml
- .github/workflows/documentation.yml
- .github/workflows/sdk-publish.yml
- .github/workflows/cli-release.yml
- .github/workflows/deploy-railway.yml

### Monitoring Files (2)
- grafana/dashboard.json
- prometheus/prometheus.yml

**Total: 63+ files**

---

*This prompt document is part of the PyBotchi project.*
*Generated by Cavin Otieno*
*Last Updated: August 2024*
