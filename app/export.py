"""
Conversation Export Module

Exports conversation history in various formats (Markdown, JSON, plain text).

Author: Cavin Otieno
Email: cavin.otieno012@gmail.com
"""

from typing import List, Dict, Optional
from datetime import datetime
from io import StringIO
import json


class ConversationExporter:
    """
    Export conversation history in various formats.

    Supported formats:
    - Markdown (.md)
    - JSON (.json)
    - Plain text (.txt)
    - HTML (.html)
    """

    @staticmethod
    def export_markdown(
        messages: List[Dict],
        session_id: str,
        title: Optional[str] = None
    ) -> str:
        """
        Export conversation as Markdown format.

        Args:
            messages: List of message dictionaries with 'role' and 'content'
            session_id: The session identifier
            title: Optional custom title

        Returns:
            Markdown-formatted string
        """
        export_title = title or f"Conversation Export - {session_id[:8]}"
        lines = [
            f"# {export_title}",
            "",
            f"**Session ID:** `{session_id}`",
            f"**Exported:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}",
            f"**Total Messages:** {len(messages)}",
            "",
            "---",
            ""
        ]

        for i, msg in enumerate(messages):
            role = msg.get("role", "unknown")
            content = msg.get("content", "")

            # Format role as header
            if role == "system":
                lines.append("### System")
            elif role == "assistant":
                lines.append("### Assistant")
            elif role == "user":
                lines.append("### User")
            else:
                lines.append(f"### {role.capitalize()}")

            # Add content with code block formatting if needed
            if len(content) > 500:
                lines.append("```")
                lines.append(content)
                lines.append("```")
            else:
                lines.append(content)

            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def export_json(
        messages: List[Dict],
        session_id: str,
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Export conversation as JSON format.

        Args:
            messages: List of message dictionaries
            session_id: The session identifier
            metadata: Optional additional metadata

        Returns:
            JSON-formatted string
        """
        export_data = {
            "session_id": session_id,
            "exported_at": datetime.utcnow().isoformat() + "Z",
            "message_count": len(messages),
            "metadata": metadata or {},
            "messages": messages
        }

        return json.dumps(export_data, indent=2, ensure_ascii=False)

    @staticmethod
    def export_plain_text(
        messages: List[Dict],
        session_id: str
    ) -> str:
        """
        Export conversation as plain text format.

        Args:
            messages: List of message dictionaries
            session_id: The session identifier

        Returns:
            Plain text formatted string
        """
        lines = [
            "=" * 60,
            f"CONVERSATION EXPORT - {session_id[:8]}",
            "=" * 60,
            f"Exported: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}",
            f"Total Messages: {len(messages)}",
            "=" * 60,
            ""
        ]

        for i, msg in enumerate(messages):
            role = msg.get("role", "unknown").upper()
            content = msg.get("content", "")

            lines.append(f"[{role}]")
            lines.append("-" * 40)
            lines.append(content)
            lines.append("")
            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def export_html(
        messages: List[Dict],
        session_id: str,
        title: Optional[str] = None
    ) -> str:
        """
        Export conversation as HTML format.

        Args:
            messages: List of message dictionaries
            session_id: The session identifier
            title: Optional custom title

        Returns:
            HTML-formatted string
        """
        export_title = title or f"Conversation - {session_id[:8]}"

        # Build message HTML
        messages_html = []
        for msg in messages:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")

            # Escape HTML special characters
            escaped_content = (
                content
                .replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace("\n", "<br>")
            )

            role_class = f"message-{role}"
            role_label = role.capitalize()

            messages_html.append(f"""
            <div class="message {role_class}">
                <div class="message-role">{role_label}</div>
                <div class="message-content">{escaped_content}</div>
            </div>
            """)

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{export_title}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            background: #f5f5f5;
        }}
        .header {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .message {{
            background: white;
            padding: 15px;
            margin-bottom: 10px;
            border-radius: 8px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }}
        .message-system {{ border-left: 4px solid #6c757d; }}
        .message-user {{ border-left: 4px solid #007bff; }}
        .message-assistant {{ border-left: 4px solid #28a745; }}
        .message-role {{
            font-size: 12px;
            font-weight: bold;
            color: #666;
            margin-bottom: 5px;
            text-transform: uppercase;
        }}
        .message-content {{
            line-height: 1.6;
            white-space: pre-wrap;
        }}
        .footer {{
            text-align: center;
            color: #666;
            margin-top: 20px;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>{export_title}</h1>
        <p><strong>Session ID:</strong> <code>{session_id}</code></p>
        <p><strong>Exported:</strong> {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}</p>
        <p><strong>Messages:</strong> {len(messages)}</p>
    </div>
    <div class="messages">
        {''.join(messages_html)}
    </div>
    <div class="footer">
        Exported by PyBotchi Agent API
    </div>
</body>
</html>"""

        return html

    @classmethod
    def export(
        cls,
        messages: List[Dict],
        session_id: str,
        format: str = "markdown",
        title: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Export conversation in the specified format.

        Args:
            messages: List of message dictionaries
            session_id: The session identifier
            format: Export format ('markdown', 'json', 'text', 'html')
            title: Optional custom title
            metadata: Optional additional metadata (used in JSON)

        Returns:
            Formatted string in the requested format
        """
        format_lower = format.lower()

        if format_lower in ("md", "markdown"):
            return cls.export_markdown(messages, session_id, title)
        elif format_lower == "json":
            return cls.export_json(messages, session_id, metadata)
        elif format_lower in ("txt", "text", "plain"):
            return cls.export_plain_text(messages, session_id)
        elif format_lower in ("html", "htm"):
            return cls.export_html(messages, session_id, title)
        else:
            raise ValueError(f"Unsupported export format: {format}. Use 'markdown', 'json', 'text', or 'html'")
