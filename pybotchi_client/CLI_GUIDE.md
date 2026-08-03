# PyBotchi CLI - Command-Line Interface Guide

Author: Cavin Otieno

A comprehensive guide to using the PyBotchi command-line interface.

## Table of Contents

- [Installation](#installation)
- [Configuration](#configuration)
- [Commands](#commands)
- [Usage Examples](#usage-examples)
- [Environment Variables](#environment-variables)

---

## Installation

### Prerequisites

- Python 3.11 or higher
- pip

### Install CLI

```bash
# Install globally
pip install pybotchi-client

# Or run directly from source
python cli/pybotchi_cli.py --help
```

---

## Configuration

### Environment Variables

```bash
# Set API base URL
export PYBOTCHI_BASE_URL=http://localhost:8000

# Set API key (if using key-based auth)
export PYBOTCHI_API_KEY=your-api-key

# Set output format (json, yaml, table)
export PYBOTCHI_OUTPUT_FORMAT=table
```

### Config File

Create `~/.pybotchi/config`:

```ini
[default]
base_url = http://localhost:8000
output_format = table
color = true

[production]
base_url = https://api.pybotchi.example.com
output_format = json
```

---

## Commands

### Authentication

#### Login
```bash
pybotchi login
```
Creates a new session and stores the token.

#### Logout
```bash
pybotchi logout
```
Clears the current session and token.

#### Status
```bash
pybotchi status
```
Shows current authentication status.

---

### Chat

#### Interactive Chat
```bash
pybotchi chat
```
Starts an interactive chat session.

#### Single Message
```bash
pybotchi chat "Hello, how are you?"
```
Sends a single message and prints the response.

#### With Session
```bash
pybotchi chat "Your message" --session-id SESSION_ID
```
Uses a specific session ID.

---

### File Operations

#### Upload File
```bash
pybotchi upload /path/to/file.txt
```
Uploads a single file.

#### Upload Multiple Files
```bash
pybotchi upload file1.txt file2.txt file3.txt
```
Uploads multiple files.

#### Download Session
```bash
pybotchi download session-id --output ./conversations/
```
Downloads conversation history.

---

### Analytics

#### Global Analytics
```bash
pybotchi analytics
```
Shows global usage analytics.

#### Session Analytics
```bash
pybotchi analytics --session-id SESSION_ID
```
Shows analytics for a specific session.

---

### Search

#### Search Conversations
```bash
pybotchi search "machine learning"
```
Searches conversations for the query.

#### With Limit
```bash
pybotchi search "python" --limit 20
```
Limits results to 20 entries.

---

### Export

#### Export to Markdown
```bash
pybotchi export session-id --format markdown --output chat.md
```
Exports conversation to markdown format.

#### Export to JSON
```bash
pybotchi export session-id --format json --output chat.json
```
Exports conversation to JSON format.

#### Export to HTML
```bash
pybotchi export session-id --format html --output chat.html
```
Exports conversation to HTML format.

---

### Cache Management

#### Cache Stats
```bash
pybotchi cache stats
```
Shows cache statistics.

#### Clear Cache
```bash
pybotchi cache clear
```
Clears the response cache.

#### Cleanup
```bash
pybotchi cache cleanup
```
Removes expired cache entries.

---

### Configuration

#### View Config
```bash
pybotchi config show
```
Shows current configuration.

#### Set Config
```bash
pybotchi config set base_url https://api.example.com
```
Sets a configuration value.

---

## Usage Examples

### Basic Chat Session

```bash
# Login
pybotchi login

# Start chatting
pybotchi chat "Hello!"
# Bot: Hello! How can I assist you today?

pybotchi chat "What is Python?"
# Bot: Python is a high-level programming language...

pybotchi chat "Thank you"
# Bot: You're welcome!

# Logout
pybotchi logout
```

### Conversation Export

```bash
# Login
pybotchi login

# Search for session
pybotchi search "project discussion"
# Results:
# - Session ID: abc123 (score: 0.95)
# - Session ID: def456 (score: 0.87)

# Export session
pybotchi export abc123 --format markdown --output project-discussion.md

# Logout
pybotchi logout
```

### Batch File Upload

```bash
# Login
pybotchi login

# Upload multiple files
pybotchi upload ./documents/*.txt

# Output:
# Uploaded: document1.txt (ID: file-001)
# Uploaded: document2.txt (ID: file-002)
# Uploaded: document3.txt (ID: file-003)

# Logout
pybotchi logout
```

### Analytics Review

```bash
# Login
pybotchi login

# View global analytics
pybotchi analytics

# Output:
# Total Sessions: 1,234
# Total Messages: 45,678
# Active Users: 89

# Logout
pybotchi logout
```

---

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `PYBOTCHI_BASE_URL` | API base URL | http://localhost:8000 |
| `PYBOTCHI_API_KEY` | API authentication key | None |
| `PYBOTCHI_OUTPUT_FORMAT` | Output format (json, yaml, table) | table |
| `PYBOTCHI_COLOR` | Enable colored output | true |
| `PYBOTCHI_TIMEOUT` | Request timeout (seconds) | 30 |

---

## Exit Codes

| Code | Description |
|------|-------------|
| 0 | Success |
| 1 | General error |
| 2 | Authentication error |
| 3 | Rate limit exceeded |
| 4 | Network error |
| 5 | Invalid arguments |

---

## Support

- Documentation: https://github.com/OumaCavin/pybotchi-docs
- Author: Cavin Otieno
- Email: cavin.otieno012@gmail.com
