# PyBotchi Client SDK

Python client library for the PyBotchi API - AI Agent Orchestration Framework.

## Installation

```bash
pip install pybotchi-client
```

## Quick Start

```python
from pybotchi_client import PyBotchiClient

# Initialize client
client = PyBotchiClient("http://localhost:8000")

# Login
client.login()

# Send a chat message
response = client.chat("Hello, how are you?")
print(response["content"])

# Upload a file
result = client.upload_file("document.pdf")

# Get analytics
analytics = client.get_analytics()
print(analytics)

# Logout
client.logout()
```

## Using Context Manager

```python
from pybotchi_client import PyBotchiClient

with PyBotchiClient("http://localhost:8000") as client:
    client.login()
    response = client.chat("Hello!")
    print(response)
# Automatically logs out on exit
```

## Documentation

- [SDK Guide](SDK_GUIDE.md) - Complete SDK documentation with advanced usage
- [CLI Guide](CLI_GUIDE.md) - Command-line interface guide

## CLI Tool

```bash
# Login
pybotchi login

# Send a message
pybotchi chat "Hello!"

# Upload a file
pybotchi upload document.pdf

# Check analytics
pybotchi analytics

# Search
pybotchi search "python"

# Export conversation
pybotchi export -f markdown -o conversation.md
```

## API Reference

### PyBotchiClient

Main client class.

#### Methods

- `login()` - Create a new session
- `logout()` - End the current session
- `chat(message)` - Send a chat message
- `upload_file(path)` - Upload a file
- `get_analytics()` - Get global analytics
- `search(query)` - Search conversations
- `export(format)` - Export conversation
- `health_check()` - Check API health

## License

Apache 2.0

## Author

Cavin Otieno - cavin.otieno012@gmail.com
