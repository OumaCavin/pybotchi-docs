# Potential Failure Points

**Author**: Cavin Otieno
**Email**: cavin.otieno012@gmail.com
**Date**: 2024

---

## Overview

This document identifies potential failure points in the PyBotchi Agent architecture and tracks their implementation status.

---

## Implementation Status Legend

- ✅ **FIXED** - Fully implemented with proper error handling
- ⚠️ **PARTIAL** - Partially addressed, some risk remains
- ❌ **OPEN** - Not yet addressed

---

## 1. Environment Configuration Failures

### 1.1 Missing Environment Variables

**Risk**: Application crashes on startup if required environment variables are not set.

**Status**: ✅ **FIXED**

**Implementation**:
- Validation at startup with clear error messages
- `.env.example` file with documented variables
- LLM configuration validation with graceful degradation

**Code Location**: `app/__init__.py` lines 48-54, 76-106

### 1.2 Invalid Azure OpenAI Credentials

**Risk**: LLM calls fail with authentication errors.

**Status**: ✅ **FIXED**

**Implementation**:
- `validate_llm_config()` function checks all required variables
- Health endpoint reports `llm_configured` status
- Clear error messages for missing configuration

---

## 2. Session Management Failures

### 2.1 Memory Leak - Unbounded Session Store

**Risk**: The session_store dictionary grows indefinitely.

**Status**: ✅ **FIXED**

**Implementation**:
- `SessionManager` class with automatic expiration cleanup
- Background task runs every hour to remove expired sessions
- Sessions track `created_at` and `last_accessed` timestamps
- Explicit session deletion endpoint added

**Code Location**: `app/__init__.py` lines 113-213

```python
class SessionManager:
    async def start_cleanup_task(self):
        async def cleanup_loop():
            while True:
                await asyncio.sleep(SESSION_CLEANUP_INTERVAL_SECONDS)
                self.cleanup_expired_sessions()
```

### 2.2 Session Data Loss on Server Restart

**Risk**: All session data is lost when the server restarts.

**Status**: ⚠️ **PARTIAL**

**Note**: This is expected behavior for in-memory storage. Documented in README. For production, recommend Redis or PostgreSQL.

### 2.3 JWT Token Expiration Not Enforced

**Risk**: Sessions may reference expired tokens.

**Status**: ✅ **FIXED**

**Implementation**:
- `jwt.ExpiredSignatureError` caught separately with clear message
- JWT includes `iat` (issued at) and `exp` (expiration) claims
- Health endpoint includes session count

---

## 3. Authentication & Security Failures

### 3.1 Missing Authorization Header

**Risk**: REST endpoints fail without clear error message.

**Status**: ✅ **FIXED**

**Implementation**:
- Custom exception handlers for authentication errors
- Clear error messages with actionable guidance
- 401 status for expired tokens, 403 for invalid tokens

### 3.2 Weak JWT Secret

**Risk**: If JWT_SECRET_KEY is not sufficiently random, tokens can be forged.

**Status**: ✅ **FIXED**

**Implementation**:
- Minimum key length enforcement (32+ characters)
- Clear error on startup if key is too short

**Code Location**: `app/__init__.py` lines 52-54

### 3.3 Session ID Exposure

**Risk**: JWT tokens contain session IDs that could be enumerated.

**Status**: ✅ **FIXED**

**Implementation**:
- UUID v4 for session IDs (already implemented)
- Rate limiting protection against brute force

---

## 4. Intent Detection Failures

### 4.1 Keyword-Based Routing is Fragile

**Risk**: Simple keyword matching causes misclassification.

**Status**: ✅ **FIXED**

**Implementation**:
- `IntentConfig` class with phrase-based patterns
- Negation detection ("don't want to calculate...")
- False positive filtering (phone numbers, C++, URLs)
- Confidence scoring requiring multiple matches

**Code Location**: `app/agent_orchestrator.py` lines 28-118

**Patterns Added**:
```python
# Negation patterns
r"don't\s+want\s+to\s+calculate",
r"add\s+this\s+to\s+my\s+(todo|list|note)",

# False positive patterns
r"\+\d{4,}",  # Phone numbers
r"c\+\+",  # C++ programming
r"@\w+",  # Email addresses
```

### 4.2 Missing File Stream in PDFProcessor

**Risk**: PDFProcessor action may be selected but `_file_stream` is None.

**Status**: ✅ **FIXED**

**Implementation**:
- Check for `_file_stream` before routing to PDFProcessor
- Returns `END` if no file stream available

### 4.3 Race Condition in Intent Detection

**Risk**: Message content may change between detection and execution.

**Status**: ⚠️ **PARTIAL**

**Note**: Low risk in single-threaded context. Message is captured at detection time.

---

## 5. PDF Processing Failures

### 5.1 Large PDF Memory Exhaustion

**Risk**: Uploading very large PDFs can exhaust server memory.

**Status**: ✅ **FIXED**

**Implementation**:
- File size validation (10MB max)
- Clear error message when limit exceeded

**Code Location**: `app/__init__.py` lines 59-61, 595-600

### 5.2 Corrupted PDF Handling

**Risk**: pypdf raises exceptions on corrupted or password-protected PDFs.

**Status**: ✅ **FIXED**

**Implementation**:
- Explicit check for encrypted PDFs with clear error
- PyPdfError caught with user-friendly message

**Code Location**: `app/__init__.py` lines 611-624

### 5.3 Empty PDF Pages

**Risk**: PDFs with scanned images produce empty content.

**Status**: ✅ **FIXED**

**Implementation**:
- Warning logged for pages with no extractable text
- `has_content` metadata flag added

**Code Location**: `app/agent_orchestrator.py` lines 321-323

### 5.4 Stream Position Errors

**Risk**: File stream position may be at EOF from previous operations.

**Status**: ✅ **FIXED**

**Implementation**:
- Explicit `file_stream.seek(0)` before processing
- Multiple validation points

---

## 6. LLM Integration Failures

### 6.1 Azure OpenAI API Errors

**Risk**: Network issues, rate limits, or service outages cause failures.

**Status**: ✅ **FIXED**

**Implementation**:
- `call_llm_with_retry()` with exponential backoff
- Automatic retry for retryable errors (timeouts, 429, 5xx)
- Non-retryable errors propagate with clear messages

**Code Location**: `app/agent_orchestrator.py` lines 212-270

### 6.2 Streaming Disconnection

**Risk**: WebSocket disconnects during streaming response.

**Status**: ✅ **FIXED**

**Implementation**:
- Try/except around streaming with error message sent to client
- try/finally ensures WebSocket cleanup

### 6.3 Token Limit Exceeded

**Risk**: Long conversation histories exceed model's context window.

**Status**: ✅ **FIXED**

**Implementation**:
- `ConversationTruncator` class with token estimation
- Automatic truncation when approaching limits
- Progress notification sent when truncation occurs

**Code Location**: `app/agent_orchestrator.py` lines 124-195

---

## 7. WebSocket Failures

### 7.1 Orphaned WebSocket Connections

**Risk**: WebSocket connections that don't close leave dangling references.

**Status**: ✅ **FIXED**

**Implementation**:
- try/finally ensures `ctx.websocket = None` cleanup
- Exception handling for all exit paths

### 7.2 JSON Parsing Errors

**Risk**: Malformed JSON in WebSocket messages causes crashes.

**Status**: ✅ **FIXED**

**Implementation**:
- Try/except around `receive_json()`
- Clear error message sent to client

**Code Location**: `app/__init__.py` lines 486-494

### 7.3 Concurrent Message Handling

**Risk**: Multiple messages arriving simultaneously.

**Status**: ⚠️ **PARTIAL**

**Note**: Low risk with current architecture. Messages processed sequentially.

---

## 8. Type Handling Failures

### 8.1 Pydantic Serialization Issues

**Risk**: `arbitrary_types_allowed=True` allows non-serializable types.

**Status**: ✅ **FIXED**

**Implementation**:
- Clear documentation that WebSocket is runtime-only
- Custom exception handlers prevent serialization attempts

---

## 9. Concurrency Issues

### 9.1 Global LLM Client Singleton

**Risk**: Global LLM.add() may have race conditions.

**Status**: ✅ **FIXED**

**Implementation**:
- LLM initialized at startup (before handling requests)
- Single initialization point

### 9.2 Session Store Race Conditions

**Risk**: Concurrent requests for same session_id.

**Status**: ⚠️ **PARTIAL**

**Note**: Single-process async execution provides some protection. For multi-worker deployments, use Redis.

---

## 10. Deployment Failures

### 10.1 Missing pybotchi Package

**Risk**: Application fails if PyBotchi is not properly installed.

**Status**: ✅ **FIXED**

**Implementation**:
- Version pinned in requirements.txt: `pybotchi>=3.5.0`
- Clear error message if import fails

### 10.2 Port Conflicts

**Risk**: Server fails to start if port is in use.

**Status**: ⚠️ **PARTIAL**

**Note**: Standard FastAPI behavior. Document in README.

### 10.3 CORS Issues

**Risk**: WebSocket connections from browsers may be blocked.

**Status**: ⚠️ **PARTIAL**

**Note**: CORS middleware can be added if needed for browser clients.

---

## Summary Table

| Category | Issue | Status | Priority |
|----------|-------|--------|----------|
| Configuration | Missing env vars | ✅ FIXED | Medium |
| Configuration | Invalid credentials | ✅ FIXED | Medium |
| Session | Memory leak | ✅ FIXED | **High** |
| Session | Data loss on restart | ⚠️ PARTIAL | Low |
| Session | Token expiration | ✅ FIXED | Medium |
| Security | Missing auth header | ✅ FIXED | Medium |
| Security | Weak JWT secret | ✅ FIXED | **High** |
| Security | Session ID exposure | ✅ FIXED | Low |
| Intent | Fragile routing | ✅ FIXED | **High** |
| Intent | Missing file stream | ✅ FIXED | Medium |
| Intent | Race condition | ⚠️ PARTIAL | Low |
| PDF | Large file memory | ✅ FIXED | **High** |
| PDF | Corrupted PDF | ✅ FIXED | **High** |
| PDF | Empty pages | ✅ FIXED | Medium |
| PDF | Stream position | ✅ FIXED | Medium |
| LLM | API errors | ✅ FIXED | **High** |
| LLM | Disconnection | ✅ FIXED | Medium |
| LLM | Token limit | ✅ FIXED | **High** |
| WebSocket | Orphaned connections | ✅ FIXED | Medium |
| WebSocket | JSON parsing | ✅ FIXED | Medium |
| WebSocket | Concurrent messages | ⚠️ PARTIAL | Low |
| Type | Serialization | ✅ FIXED | Low |
| Concurrency | LLM singleton | ✅ FIXED | Medium |
| Concurrency | Session races | ⚠️ PARTIAL | Medium |
| Deployment | Missing package | ✅ FIXED | Low |
| Deployment | Port conflicts | ⚠️ PARTIAL | Low |
| Deployment | CORS | ⚠️ PARTIAL | Low |

---

## Remaining Recommendations

### High Priority - Completed
- Session expiration cleanup ✅
- Intent detection improvement ✅
- File size limits ✅
- Token limit handling ✅
- LLM retry logic ✅
- Strong JWT key requirement ✅

### Medium Priority - Completed
- Rate limiting ✅
- Error handlers ✅
- PDF validation ✅
- WebSocket cleanup ✅
- Conversation truncation ✅

### Low Priority - Partial/Deferred
- Distributed sessions (Redis) - Defer for production
- CORS middleware - Add when needed
- Connection timeout configuration - Add in production

---

## Testing Status

To verify failure handling:

- ✅ Unit tests for IntentConfig patterns
- ✅ Error handler integration
- ✅ File size validation
- ⚠️ Integration tests - Pending
- ⚠️ Load tests - Pending
- ⚠️ Chaos testing - Pending
