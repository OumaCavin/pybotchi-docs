# PyBotchi - Session Documentation

## Author: Cavin Otieno

---

## Session Overview

This document captures all key decisions, implementations, and configurations made during the development session for the PyBotchi project.

---

## 1. Project Repositories

### Primary Repository
- **Name:** `pybotchi-state-routing-docs`
- **URL:** https://github.com/OumaCavin/pybotchi-state-routing-docs
- **Description:** PyBotchi - LLM-based Semantic Routing API with FastAPI

### Deployment Repository
- **Name:** `pybotchi-deploy`
- **Local Path:** `/workspace/pybotchi-deploy/`
- **Description:** Docker-based deployment configuration

---

## 2. Implemented Features

### Core Features

1. **LLM-based Semantic Routing**
   - Intent classification using Azure OpenAI
   - Dynamic action selection based on user intent
   - Configurable LLM endpoint and model

2. **Session Management**
   - JWT-based authentication
   - Session isolation per user/token
   - Automatic session cleanup
   - Configurable session expiry

3. **Multi-format File Processing**
   - PDF extraction (PyPDF2)
   - DOCX parsing (python-docx)
   - XLSX handling (openpyxl)
   - CSV reading
   - Plain text files

4. **Rate Limiting**
   - Token bucket algorithm
   - Configurable window and limits
   - Per-client tracking

5. **Usage Analytics**
   - Request tracking
   - Token usage monitoring
   - Session statistics
   - Thread-safe implementation

6. **Conversation Export**
   - Markdown format
   - JSON format
   - HTML format
   - Plain text format

7. **Full-text Search**
   - Inverted index implementation
   - TF-IDF scoring
   - Session-specific search
   - Relevance ranking

8. **Response Caching**
   - LRU cache with TTL
   - Configurable cache size
   - Statistics tracking
   - Automatic cleanup

### Infrastructure

1. **Comprehensive Test Suite**
   - Session management tests
   - Rate limiting tests
   - Analytics tests
   - Export tests
   - Search tests
   - Cache tests
   - File processor tests

2. **CI/CD Pipeline**
   - GitHub Actions workflows
   - Linting (ruff, black)
   - Type checking (mypy)
   - Security scanning (bandit)
   - Docker builds
   - Test coverage reports

3. **Structured Logging**
   - JSON output format
   - Colored console output
   - Request ID tracking
   - Error handling

---

## 3. Configuration

### Environment Variables

```bash
# Azure OpenAI (Required for LLM functionality)
AZURE_OPENAI_API_KEY=your_api_key
AZURE_OPENAI_API_BASE=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4
AZURE_OPENAI_API_VERSION=2024-01-01

# JWT (Required for sessions)
JWT_SECRET_KEY=your_secret_key_at_least_32_chars

# Optional
SESSION_EXPIRY_HOURS=24
SESSION_CLEANUP_INTERVAL_SECONDS=3600
RATE_LIMIT_WINDOW_SECONDS=60
RATE_LIMIT_MAX_REQUESTS=30
MAX_FILE_SIZE_MB=10
```

---

## 4. API Endpoints

### Health & Info
- `GET /health` - Health check
- `GET /info` - Application info

### Session Management
- `POST /session` - Create new session
- `GET /session/{id}` - Get session
- `GET /sessions` - List sessions
- `DELETE /session/{id}` - Delete session

### Messaging
- `POST /session/{id}/message` - Send message
- `POST /session/{id}/post` - Post to action
- `GET /session/{id}/history` - Get history

### File Upload
- `POST /upload-file` - Upload file
- `GET /files/{session_id}` - List session files

### Search
- `GET /search` - Search conversations
- `POST /search/index-session` - Index session

### Analytics
- `GET /analytics/global` - Global stats
- `GET /analytics/session/{id}` - Session stats
- `GET /analytics/metrics` - Detailed metrics

### Export
- `GET /session/{id}/export` - Export conversation

### Cache
- `GET /cache/stats` - Cache statistics
- `DELETE /cache/clear` - Clear cache
- `DELETE /cache/cleanup` - Cleanup expired

---

## 5. Directory Structure

```
pybotchi-docs/
├── app/
│   ├── __init__.py          # Main application
│   ├── analytics.py          # Usage tracking
│   ├── cache.py              # Response caching
│   ├── export.py             # Conversation export
│   ├── file_processor.py     # File handling
│   ├── logging_config.py     # Logging setup
│   ├── orchestrator.py       # Action routing
│   ├── pybot.py              # Core PyBot
│   └── search.py             # Full-text search
├── tests/
│   ├── __init__.py
│   ├── test_session_management.py
│   ├── test_rate_limiting.py
│   ├── test_analytics.py
│   ├── test_export.py
│   ├── test_search.py
│   ├── test_cache.py
│   └── test_file_processor.py
├── .github/
│   └── workflows/
│       ├── ci.yml            # Main CI pipeline
│       └── test.yml          # Coverage reports
├── docs/                     # Documentation
├── pybotchi-deploy/          # Docker deployment
│   ├── Dockerfile
│   ├── docker-compose.yml
│   ├── nginx/
│   ├── scripts/
│   └── docs/
├── requirements.txt
├── pytest.ini
├── pyproject.toml
├── README.md
├── DEPLOYMENT.md
├── ARCHITECTURE.md
└── FAILURE_POINTS.md
```

---

## 6. Git Commits Summary

| Commit | Description |
|--------|-------------|
| `8c6418a` | Initial orchestrator refactoring |
| `fcd12f9` | Error handling and datetime fixes |
| `d033ecc` | Feature implementations (analytics, export, files, search, caching) |
| `a9c505c` | Deployment documentation (Dockerfile, docker-compose, etc.) |
| `15c2ee4` | Test suite and CI/CD pipeline |

---

## 7. Deployment Options

### Docker (Recommended)

```bash
cd pybotchi-deploy
cp .env.example .env
# Edit .env with credentials
chmod +x scripts/*.sh
./scripts/deploy.sh deploy
```

### Cloud Platforms

- AWS (ECS, EKS, Lightsail)
- Google Cloud (Cloud Run, GKE)
- Azure (Container Instances, AKS)
- Heroku
- Railway
- Render

See `DEPLOYMENT.md` for detailed instructions.

---

## 8. Testing

### Run Tests

```bash
# Install dependencies
pip install -r requirements.txt

# Run tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html
```

### Test Services

```bash
# Health check
curl http://localhost:8000/health

# Create session
curl -X POST http://localhost:8000/session

# Send message
curl -X POST http://localhost:8000/session/{id}/message \
  -H "Content-Type: application/json" \
  -d '{"content": "Hello"}'
```

---

## 9. Troubleshooting

### Azure OpenAI Not Configured

```
WARNING: Azure OpenAI not configured. LLM features will be unavailable.
```

**Fix:** Set the Azure OpenAI environment variables in `.env`

### Port Already in Use

```bash
# Check what's using the port
lsof -i :8000

# Change port
PORT=8001 uvicorn app:app
```

### Docker Build Fails

```bash
# Rebuild without cache
docker build --no-cache -t pybotchi .

# Check logs
docker compose logs api
```

---

## 10. Key Decisions

1. **Multi-stage Dockerfile** - Optimized image size with builder pattern
2. **JWT Sessions** - Stateless authentication with configurable expiry
3. **Inverted Index Search** - Efficient full-text search without external DB
4. **LRU Cache** - Memory-efficient caching with TTL expiration
5. **GitHub Actions** - CI/CD for automated testing and deployment

---

## 11. Pending Tasks

- [ ] Create `pybotchi-deploy` remote repository on GitHub
- [ ] Set up actual Azure OpenAI credentials
- [ ] Configure domain and SSL certificates
- [ ] Set up monitoring alerts
- [ ] Implement blue-green deployment

---

## 12. Contact

- **Author:** Cavin Otieno
- **Email:** cavin.otieno012@gmail.com
- **GitHub:** https://github.com/OumaCavin

---

**Last Updated:** 2024
