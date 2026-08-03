# PyBotchi Client SDK - Complete Guide

Author: Cavin Otieno

A comprehensive guide to using the PyBotchi Python Client SDK for AI agent orchestration.

## Table of Contents

- [Installation](#installation)
- [Quick Start](#quick-start)
- [Authentication](#authentication)
- [Chat Interactions](#chat-interactions)
- [File Operations](#file-operations)
- [Analytics and Monitoring](#analytics-and-monitoring)
- [Search Functionality](#search-functionality)
- [Export Capabilities](#export-capabilities)
- [Cache Management](#cache-management)
- [Error Handling](#error-handling)
- [Advanced Usage](#advanced-usage)
- [API Reference](#api-reference)

---

## Installation

### From PyPI (Recommended)

```bash
pip install pybotchi-client
```

### From Source

```bash
git clone https://github.com/OumaCavin/pybotchi-docs.git
cd pybotchi-docs
pip install -e .
```

### Development Installation

```bash
pip install pybotchi-client[dev]
```

---

## Quick Start

### Basic Usage

```python
from pybotchi_client import PyBotchiClient

# Initialize client
client = PyBotchiClient("http://localhost:8000")

# Login
client.login()

# Send a message
response = client.chat("Hello, how are you?")
print(response)

# Logout when done
client.logout()
```

### Using Context Manager (Recommended)

```python
from pybotchi_client import PyBotchiClient

with PyBotchiClient("http://localhost:8000") as client:
    response = client.chat("Hello!")
    print(response)
```

---

## Authentication

### Automatic Login

```python
from pybotchi_client import PyBotchiClient

client = PyBotchiClient("http://localhost:8000")
session = client.login()

print(f"Session ID: {session.get('session_id')}")
print(f"Token: {session.get('token')[:20]}...")
```

### Check Authentication Status

```python
if client.is_authenticated():
    print("Client is logged in")
else:
    print("Client is not logged in")
```

### Logout

```python
client.logout()
```

---

## Chat Interactions

### Simple Chat

```python
response = client.chat("What is Python?")
print(response)
```

### With Session ID

```python
session_id = "your-session-id"
response = client.chat(
    message="Explain machine learning",
    session_id=session_id
)
```

### Streaming Response

```python
for chunk in client.chat_stream("Tell me a story"):
    print(chunk, end="", flush=True)
```

---

## File Operations

### Upload Single File

```python
result = client.upload_file("/path/to/document.pdf")
print(f"File ID: {result.get('file_id')}")
```

### Upload Multiple Files

```python
files = [
    "/path/to/file1.txt",
    "/path/to/file2.txt",
    "/path/to/file3.txt"
]

results = client.upload_files(files)

for result in results:
    if "error" in result:
        print(f"Failed: {result['file']} - {result['error']}")
    else:
        print(f"Success: {result.get('file_id')}")
```

### Error Handling

```python
try:
    result = client.upload_file("/path/to/nonexistent.txt")
except FileUploadError as e:
    print(f"Upload failed: {e}")
```

---

## Analytics and Monitoring

### Global Analytics

```python
analytics = client.get_analytics()
print(f"Total sessions: {analytics.get('total_sessions')}")
print(f"Total messages: {analytics.get('total_messages')}")
```

### Session Analytics

```python
session_stats = client.get_session_analytics()
print(f"Messages in session: {session_stats.get('message_count')}")
```

### Detailed Metrics

```python
metrics = client.get_metrics()
for metric in metrics.get('data', []):
    print(f"{metric['name']}: {metric['value']}")
```

---

## Search Functionality

### Basic Search

```python
results = client.search("machine learning")
for result in results.get('results', []):
    print(f"Session: {result['session_id']}")
    print(f"Relevance: {result['score']}")
```

### Limited Results

```python
results = client.search("Python", limit=5)
```

### Index Session for Search

```python
client.index_session(session_id="your-session-id")
```

---

## Export Capabilities

### Export Formats

```python
# Markdown format
md_export = client.export(format="markdown")

# JSON format
json_export = client.export(format="json")

# HTML format
html_export = client.export(format="html")

# Plain text
text_export = client.export(format="text")
```

### Export to File

```python
output_path = client.export_to_file(
    output_path="./conversation.md",
    format="markdown"
)
print(f"Exported to: {output_path}")
```

---

## Cache Management

### Get Cache Statistics

```python
stats = client.get_cache_stats()
print(f"Cache entries: {stats.get('entries')}")
print(f"Cache size: {stats.get('size_bytes')} bytes")
```

### Clear Cache

```python
result = client.clear_cache()
print(f"Cleared: {result.get('cleared_entries')} entries")
```

### Cleanup Expired Entries

```python
result = client.cleanup_cache()
print(f"Removed: {result.get('removed_entries')} expired entries")
```

---

## Error Handling

### Exception Types

```python
from pybotchi_client import (
    PyBotchiClient,
    PyBotchiError,
    AuthenticationError,
    RateLimitError,
    APIError
)

try:
    client = PyBotchiClient("http://localhost:8000")
    client.chat("Hello")
except AuthenticationError:
    print("Please login first")
except RateLimitError as e:
    print(f"Rate limited: {e}")
except APIError as e:
    print(f"API error: {e}")
except PyBotchiError as e:
    print(f"General error: {e}")
```

### Connection Errors

```python
try:
    client = PyBotchiClient("http://invalid-host:8000")
    client.health_check()
except APIError as e:
    if "Could not connect" in str(e):
        print("Server is unreachable")
```

---

## Advanced Usage

### Custom Timeout

```python
client = PyBotchiClient(
    base_url="http://localhost:8000",
    timeout=60  # 60 seconds
)
```

### Retry Configuration

```python
client = PyBotchiClient(
    base_url="http://localhost:8000",
    max_retries=5  # More retries for critical operations
)
```

### Health Check

```python
if client.is_healthy():
    print("API is healthy and ready")
else:
    print("API is not available")
```

### Multiple Sessions

```python
# Create separate clients for different sessions
client1 = PyBotchiClient("http://localhost:8000")
client2 = PyBotchiClient("http://localhost:8000")

session1 = client1.login()
session2 = client2.login()

# Each session is independent
response1 = client1.chat("Session 1 message", session_id=session1["session_id"])
response2 = client2.chat("Session 2 message", session_id=session2["session_id"])
```

---

## API Reference

### PyBotchiClient

#### Constructor

```python
PyBotchiClient(
    base_url: str = "http://localhost:8000",
    token: str = None,
    timeout: int = 30,
    max_retries: int = 3
)
```

#### Methods

| Method | Description |
|--------|-------------|
| `login()` | Create a new session and authenticate |
| `logout()` | Clear the current session |
| `is_authenticated()` | Check authentication status |
| `chat(message, session_id, stream)` | Send a chat message |
| `chat_stream(message)` | Send a message with streaming |
| `upload_file(file_path, session_id)` | Upload a single file |
| `upload_files(file_paths)` | Upload multiple files |
| `get_analytics()` | Get global analytics |
| `get_session_analytics(session_id)` | Get session analytics |
| `get_metrics()` | Get detailed metrics |
| `search(query, limit)` | Search conversations |
| `index_session(session_id)` | Index a session for search |
| `export(format, session_id)` | Export conversation |
| `export_to_file(output_path, format, session_id)` | Export to file |
| `get_cache_stats()` | Get cache statistics |
| `clear_cache()` | Clear the response cache |
| `cleanup_cache()` | Clean expired cache entries |
| `health_check()` | Check API health |
| `is_healthy()` | Check if API is healthy |

---

## Configuration

### Environment Variables

```bash
# Optional: Set default base URL
export PYBOTCHI_BASE_URL=http://localhost:8000

# Optional: Set default timeout
export PYBOTCHI_TIMEOUT=60
```

### Configuration File

Create a `~/.pybotchi` config file:

```ini
[default]
base_url = http://localhost:8000
timeout = 30
max_retries = 3

[production]
base_url = https://api.pybotchi.example.com
timeout = 60
```

---

## Best Practices

1. **Use Context Managers**: Always use `with` statements for automatic cleanup
2. **Handle Exceptions**: Implement proper error handling for production code
3. **Set Appropriate Timeouts**: Adjust timeouts based on expected response times
4. **Monitor Rate Limits**: Implement exponential backoff for rate-limited requests
5. **Use Session IDs**: Maintain consistent sessions for related conversations
6. **Cache Wisely**: Clear cache periodically to free up memory

---

## Support

- Documentation: https://github.com/OumaCavin/pybotchi-docs
- Issues: https://github.com/OumaCavin/pybotchi-docs/issues
- Author: Cavin Otieno
- Email: cavin.otieno012@gmail.com
