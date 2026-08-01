#!/usr/bin/env python3
# =============================================================================
# PyBotchi CLI - Command Line Interface
# Author: Cavin Otieno
# Usage: pybotchi [--help]
# =============================================================================

import os
import sys
import json
import argparse
import requests
from typing import Optional
from datetime import datetime

# Configuration
DEFAULT_BASE_URL = os.getenv("PYBOTCHI_URL", "http://localhost:8000")
CONFIG_DIR = os.path.expanduser("~/.pybotchi")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")


# =============================================================================
# Configuration Management
# =============================================================================

def load_config() -> dict:
    """Load configuration from file."""
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE) as f:
            return json.load(f)
    return {"base_url": DEFAULT_BASE_URL, "token": None}


def save_config(config: dict):
    """Save configuration to file."""
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)


def get_base_url() -> str:
    """Get the API base URL."""
    config = load_config()
    return config.get("base_url", DEFAULT_BASE_URL)


def get_token() -> Optional[str]:
    """Get stored authentication token."""
    config = load_config()
    return config.get("token")


def set_token(token: str):
    """Store authentication token."""
    config = load_config()
    config["token"] = token
    save_config(config)


# =============================================================================
# API Functions
# =============================================================================

def api_get(endpoint: str, params: dict = None) -> dict:
    """Make GET request to API."""
    url = f"{get_base_url()}{endpoint}"
    headers = {}

    token = get_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"

    response = requests.get(url, headers=headers, params=params)
    response.raise_for_status()
    return response.json()


def api_post(endpoint: str, data: dict = None, files: dict = None) -> dict:
    """Make POST request to API."""
    url = f"{get_base_url()}{endpoint}"
    headers = {}

    token = get_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"

    if files:
        response = requests.post(url, headers=headers, files=files)
    else:
        response = requests.post(url, headers=headers, json=data)

    response.raise_for_status()
    return response.json()


def api_delete(endpoint: str) -> dict:
    """Make DELETE request to API."""
    url = f"{get_base_url()}{endpoint}"
    headers = {}

    token = get_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"

    response = requests.delete(url, headers=headers)
    response.raise_for_status()
    return response.json()


# =============================================================================
# Commands
# =============================================================================

def cmd_login(args):
    """Login and create a session."""
    try:
        result = api_post("/session")
        set_token(result["token"])
        print(f"Successfully logged in!")
        print(f"Session ID: {result['session_id']}")
        print(f"Token saved to {CONFIG_FILE}")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_logout(args):
    """Logout and clear session."""
    config = load_config()
    if config.get("token"):
        config["token"] = None
        save_config(config)
        print("Logged out successfully")
    else:
        print("Not logged in")


def cmd_status(args):
    """Show current status."""
    config = load_config()
    print(f"Base URL: {config.get('base_url', DEFAULT_BASE_URL)}")
    print(f"Token: {'Configured' if config.get('token') else 'Not configured'}")


def cmd_health(args):
    """Check API health."""
    try:
        result = api_get("/health")
        print(f"Status: {result.get('status', 'unknown')}")
        print(f"Timestamp: {result.get('timestamp', 'N/A')}")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_chat(args):
    """Send a chat message."""
    if not get_token():
        print("Error: Not logged in. Run 'pybotchi login' first.", file=sys.stderr)
        sys.exit(1)

    try:
        result = api_post("/session/test_session/message", {"content": args.message})
        print(result.get("content", ""))
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_upload(args):
    """Upload a file."""
    if not get_token():
        print("Error: Not logged in. Run 'pybotchi login' first.", file=sys.stderr)
        sys.exit(1)

    if not os.path.exists(args.file):
        print(f"Error: File not found: {args.file}", file=sys.stderr)
        sys.exit(1)

    try:
        with open(args.file, "rb") as f:
            files = {"file": (os.path.basename(args.file), f)}
            result = api_post("/upload-file", files=files)
        print(f"File uploaded successfully!")
        print(f"Filename: {result.get('filename', args.file)}")
        print(f"Size: {result.get('size', 'N/A')} bytes")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_analytics(args):
    """Show analytics."""
    try:
        result = api_get("/analytics/global")
        print(json.dumps(result, indent=2))
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_search(args):
    """Search conversations."""
    if not get_token():
        print("Error: Not logged in. Run 'pybotchi login' first.", file=sys.stderr)
        sys.exit(1)

    try:
        result = api_get("/search", {"query": args.query})
        print(json.dumps(result, indent=2))
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_export(args):
    """Export conversation."""
    if not get_token():
        print("Error: Not logged in. Run 'pybotchi login' first.", file=sys.stderr)
        sys.exit(1)

    try:
        result = api_get(f"/session/{get_token()}/export", {"format": args.format})

        if args.output:
            with open(args.output, "w") as f:
                f.write(result.get("content", ""))
            print(f"Exported to {args.output}")
        else:
            print(result.get("content", ""))
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_cache_stats(args):
    """Show cache statistics."""
    try:
        result = api_get("/cache/stats")
        print(json.dumps(result, indent=2))
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_clear_cache(args):
    """Clear the cache."""
    try:
        api_delete("/cache/clear")
        print("Cache cleared successfully")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_config(args):
    """Configure settings."""
    config = load_config()

    if args.url:
        config["base_url"] = args.url
        save_config(config)
        print(f"Base URL set to {args.url}")

    if args.reset:
        config = {"base_url": DEFAULT_BASE_URL, "token": None}
        save_config(config)
        print("Configuration reset to defaults")


# =============================================================================
# Main
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="PyBotchi CLI - Command line interface for PyBotchi API",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Login
    login_parser = subparsers.add_parser("login", help="Login and create session")
    login_parser.set_defaults(func=cmd_login)

    # Logout
    logout_parser = subparsers.add_parser("logout", help="Logout and clear session")
    logout_parser.set_defaults(func=cmd_logout)

    # Status
    status_parser = subparsers.add_parser("status", help="Show current status")
    status_parser.set_defaults(func=cmd_status)

    # Health
    health_parser = subparsers.add_parser("health", help="Check API health")
    health_parser.set_defaults(func=cmd_health)

    # Chat
    chat_parser = subparsers.add_parser("chat", help="Send chat message")
    chat_parser.add_argument("message", help="Message to send")
    chat_parser.set_defaults(func=cmd_chat)

    # Upload
    upload_parser = subparsers.add_parser("upload", help="Upload file")
    upload_parser.add_argument("file", help="File to upload")
    upload_parser.set_defaults(func=cmd_upload)

    # Analytics
    analytics_parser = subparsers.add_parser("analytics", help="Show analytics")
    analytics_parser.set_defaults(func=cmd_analytics)

    # Search
    search_parser = subparsers.add_parser("search", help="Search conversations")
    search_parser.add_argument("query", help="Search query")
    search_parser.set_defaults(func=cmd_search)

    # Export
    export_parser = subparsers.add_parser("export", help="Export conversation")
    export_parser.add_argument("-f", "--format", default="markdown", choices=["markdown", "json", "html", "text"],
                              help="Export format")
    export_parser.add_argument("-o", "--output", help="Output file")
    export_parser.set_defaults(func=cmd_export)

    # Cache stats
    cache_parser = subparsers.add_parser("cache", help="Cache operations")
    cache_subparsers = cache_parser.add_subparsers()

    stats_parser = cache_subparsers.add_parser("stats", help="Show cache statistics")
    stats_parser.set_defaults(func=cmd_cache_stats)

    clear_parser = cache_subparsers.add_parser("clear", help="Clear cache")
    clear_parser.set_defaults(func=cmd_clear_cache)

    # Config
    config_parser = subparsers.add_parser("config", help="Configure settings")
    config_parser.add_argument("--url", help="Set API base URL")
    config_parser.add_argument("--reset", action="store_true", help="Reset to defaults")
    config_parser.set_defaults(func=cmd_config)

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    args.func(args)


if __name__ == "__main__":
    main()
