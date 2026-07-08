# Potential Failure Points

**Author**: Cavin Otieno
**Email**: cavin.otieno012@gmail.com
**Date**: 2024

---

## Overview

This document identifies potential failure points in the PyBotchi Agent architecture and provides mitigation strategies for each.

---

## 1. Environment Configuration Failures

### 1.1 Missing Environment Variables

**Risk**: Application crashes on startup if required environment variables are not set.

```
FATAL ERROR: JWT_SECRET_KEY is not set in your .env file.
```

**Mitigation**:
- Validate all required environment variables at startup
- Provide clear error messages indicating which variables are missing
- Create a `.env.example` file with all required variables documented

**Current Status**: JWT_SECRET_KEY validation exists at line 43-45 in `app/__init__.py`

### 1.2 Invalid Azure OpenAI Credentials

**Risk**: LLM calls fail with authentication errors.

**Mitigation**:
- Implement connection test on startup
- Add health check endpoint that verifies LLM connectivity
- Cache retry logic with exponential backoff

---

## 2. Session Management Failures

### 2.1 Memory Leak - Unbounded Session Store

**Risk**: The `session_store` dictionary grows indefinitely as new sessions are created. Old sessions are never cleaned up, leading to memory exhaustion.

```python
# Current implementation - no cleanup mechanism
session_store: dict = {}
```

**Mitigation**:
- Implement session expiration based on JWT expiry time
- Add background task to periodically clean up expired sessions
- Consider using Redis or similar for production deployments

### 2.2 Session Data Loss on Server Restart

**Risk**: All session data is lost when the server restarts since `session_store` is in-memory.

**Mitigation**:
- For production: Use persistent storage (Redis, PostgreSQL)
- For development: Accept that sessions are ephemeral
- Document this limitation clearly

### 2.3 JWT Token Expiration Not Enforced

**Risk**: Sessions may reference expired tokens if server time drifts.

**Mitigation**:
- Always validate JWT expiration
- Consider adding a grace period for token renewal
- Implement token refresh mechanism

---

## 3. Authentication & Security Failures

### 3.1 Missing Authorization Header

**Risk**: REST endpoints fail without clear error message when token is missing.

**Current Issue**: FastAPI's `Security(security)` returns 403 without helpful context.

**Mitigation**:
- Custom exception handler for authentication errors
- Clear error messages guiding users to include Bearer token

### 3.2 Weak JWT Secret

**Risk**: If JWT_SECRET_KEY is not sufficiently random, tokens can be forged.

**Mitigation**:
- Enforce minimum key length (32+ characters)
- Provide tooling to generate secure keys
- Document secure key generation in README

### 3.3 Session ID Exposure

**Risk**: JWT tokens contain session IDs that could be enumerated.

**Mitigation**:
- Use UUID v4 for session IDs (already implemented)
- Rate limit session creation
- Monitor for brute-force attempts

---

## 4. Intent Detection Failures

### 4.1 Keyword-Based Routing is Fragile

**Risk**: Intent detection relies on simple keyword matching which can:
- Misclassify innocent messages containing math symbols
- Fail to detect intent when users use synonyms
- Route to wrong action with ambiguous queries

```python
# Fragile example
math_keywords = ["calculate", "solve", "math", "+", "-", "*", "/"]
if any(keyword in user_message for keyword in math_keywords):
    return [self.MathSolver]
```

**Example Failures**:
- "Add this to my todo list" → incorrectly routed to MathSolver
- "Calculate the distance" (not a math question) → incorrectly routed to MathSolver
- User uploads PDF but message says "read this" (no PDF keyword) → no routing

**Mitigation**:
- Use more sophisticated NLP for intent classification
- Add confidence thresholds before routing
- Implement fallback to general chat for low-confidence matches
- Include negation detection ("I don't want to calculate...")

### 4.2 Missing File Stream in PDFProcessor

**Risk**: PDFProcessor action may be selected but `_file_stream` is None, causing unexpected END return.

```python
# In child_selection
if any(keyword in user_message for keyword in pdf_keywords):
    if hasattr(self, '_file_stream') and self._file_stream:
        return [self.PDFProcessor]
```

**Current Mitigation**: Check for `_file_stream` existence before routing to PDFProcessor.

### 4.3 Race Condition in Intent Detection

**Risk**: Message content may change between intent detection and action execution.

**Mitigation**:
- Pass immutable message snapshot to action
- Use consistent hashing of message content for correlation

---

## 5. PDF Processing Failures

### 5.1 Large PDF Memory Exhaustion

**Risk**: Uploading very large PDFs can exhaust server memory during processing.

**Mitigation**:
- Implement file size limits (e.g., 10MB max)
- Add streaming extraction for large files
- Set reasonable pypdf reader limits

### 5.2 Corrupted PDF Handling

**Risk**: pypdf raises exceptions on corrupted or password-protected PDFs.

**Example Error**:
```
PyPdfError: File has not been decrypted and requires a password.
```

**Mitigation**:
- Catch specific pypdf exceptions
- Return user-friendly error messages
- Log detailed errors for debugging

### 5.3 Empty PDF Pages

**Risk**: PDFs with no extractable text (scanned images) produce empty content.

**Current Behavior**: Empty strings are stored and may confuse LLM grounding.

**Mitigation**:
- Warn users about image-only PDFs
- Consider OCR integration for scanned documents
- Validate extracted content before storing

### 5.4 Stream Position Errors

**Risk**: File stream position may be at EOF from previous operations, causing no pages to be processed.

**Current Mitigation**: Explicit `file_stream.seek(0)` before processing.

---

## 6. LLM Integration Failures

### 6.1 Azure OpenAI API Errors

**Risk**: Network issues, rate limits, or service outages cause LLM calls to fail.

**Potential Errors**:
- `RateLimitError`: Too many requests
- `AuthenticationError`: Invalid API key
- `ServiceUnavailableError`: Azure OpenAI downtime
- `APIResponseValidationError`: Malformed response

**Mitigation**:
- Implement retry logic with exponential backoff
- Add circuit breaker pattern for repeated failures
- Return graceful error messages to users
- Implement timeout handling

### 6.2 Streaming Disconnection

**Risk**: WebSocket disconnects during streaming response, leaving incomplete data.

**Mitigation**:
- Track streaming state
- Implement reconnection logic
- Consider message acknowledgment protocol

### 6.3 Token Limit Exceeded

**Risk**: Long conversation histories exceed model's context window.

**Example Error**:
```
InvalidRequestError: This model's maximum context length is 128000 tokens
```

**Mitigation**:
- Implement conversation truncation strategy
- Track token usage per session
- Warn users before hitting limits
- Implement sliding window summarization

---

## 7. WebSocket Failures

### 7.1 Orphaned WebSocket Connections

**Risk**: WebSocket connections that don't properly close leave dangling references in context.

**Current Issue**: Exception handling sets `ctx.websocket = None`, but unexpected exits may skip this.

**Mitigation**:
- Use try/finally to ensure cleanup
- Implement connection heartbeat/ping
- Set connection timeout

### 7.2 JSON Parsing Errors

**Risk**: Malformed JSON in WebSocket messages causes crashes.

**Example**:
```python
data = await websocket.receive_json()  # Raises DecodeError on bad JSON
```

**Mitigation**:
- Wrap in try/except with error response
- Validate message schema before processing
- Return clear error to client

### 7.3 Concurrent Message Handling

**Risk**: Multiple messages arriving simultaneously on same WebSocket.

**Current Issue**: No message queue or serialization.

**Mitigation**:
- Implement message queue per connection
- Process messages sequentially
- Reject new messages while previous is processing

---

## 8. Type Handling Failures

### 8.1 Pydantic Serialization Issues

**Risk**: `arbitrary_types_allowed=True` allows non-serializable types (WebSocket) but can cause issues if context is ever serialized.

**Current Implementation**:
```python
class AgentSessionContext(Context):
    model_config = ConfigDict(arbitrary_types_allowed=True)
    websocket: Optional[Any] = None  # Runtime-only, not serializable
```

**Mitigation**:
- Document that WebSocket is runtime-only
- Implement custom serializers if needed
- Never serialize context containing active WebSocket

---

## 9. Concurrency Issues

### 9.1 Global LLM Client Singleton

**Risk**: The global `LLM.add()` and singleton access may have race conditions under high concurrency.

```python
azure_llm = AzureChatOpenAI(...)
LLM.add(base=azure_llm)  # Global state modification
```

**Mitigation**:
- Initialize LLM at application startup (before handling requests)
- Consider connection pooling for high-throughput scenarios

### 9.2 Session Store Race Conditions

**Risk**: Concurrent requests for same session_id could cause inconsistent state.

**Mitigation**:
- Use asyncio locks for session access
- Consider async-safe data structures

---

## 10. Deployment Failures

### 10.1 Missing pybotchi Package

**Risk**: Application fails if PyBotchi is not properly installed or version is incompatible.

**Mitigation**:
- Pin pybotchi version in requirements.txt: `pybotchi>=3.5.0`
- Document minimum version requirements

### 10.2 Port Conflicts

**Risk**: Server fails to start if port 8000 is in use.

**Current Behavior**: uvicorn fails with binding error.

**Mitigation**:
- Document port configuration option
- Provide clear error message suggesting alternative port

### 10.3 CORS Issues

**Risk**: WebSocket connections from browsers may be blocked by CORS policy.

**Mitigation**:
- Configure FastAPI CORS middleware
- Document required headers for cross-origin requests

---

## Priority Recommendations

### High Priority (Address Immediately)

1. **Session Expiration Cleanup**: Implement background task to clean up expired sessions
2. **File Size Limits**: Add validation for uploaded PDF size
3. **Error Handling**: Comprehensive exception handling for LLM and PDF operations
4. **Intent Detection**: Improve routing accuracy to prevent misclassification

### Medium Priority (Address Before Production)

1. **Conversation Truncation**: Prevent token limit exhaustion
2. **WebSocket Cleanup**: Ensure proper resource cleanup on disconnect
3. **Rate Limiting**: Protect against abuse
4. **Connection Retry**: Implement retry logic for transient failures

### Low Priority (Nice to Have)

1. **Token Refresh**: Allow session renewal without creating new sessions
2. **Metrics/Observability**: Add request tracing and monitoring
3. **OCR Integration**: Handle scanned image PDFs
4. **Distributed Sessions**: Support Redis-backed session store

---

## Testing Recommendations

To verify failure handling:

1. **Unit Tests**: Test each child action with mock context
2. **Integration Tests**: Test end-to-end flows with test Azure OpenAI
3. **Chaos Testing**: Simulate network failures, timeouts, large payloads
4. **Security Tests**: Verify authentication bypass attempts fail
5. **Load Tests**: Verify behavior under concurrent requests

---

## Summary

| Category | Risk Level | Count |
|----------|------------|-------|
| Configuration | Medium | 2 |
| Session Management | High | 3 |
| Security | Medium | 3 |
| Intent Detection | High | 3 |
| PDF Processing | Medium | 4 |
| LLM Integration | High | 3 |
| WebSocket | Medium | 3 |
| Type Handling | Low | 1 |
| Concurrency | Medium | 2 |
| Deployment | Low | 3 |

**Total Identified Issues**: 24
**High Priority**: 7
**Medium Priority**: 10
**Low Priority**: 7

The most critical areas to address are: session management (memory leak), intent detection accuracy, and LLM error handling.
