# =============================================================================
# PyBotchi - Webhook Support
# Author: Cavin Otieno
# =============================================================================

import os
import asyncio
import logging
import json
import hashlib
import hmac
from typing import Optional, Dict, List, Callable, Any
from datetime import datetime, timezone
from enum import Enum
from dataclasses import dataclass, field
import httpx

logger = logging.getLogger(__name__)


# =============================================================================
# Event Types
# =============================================================================

class WebhookEvent(str, Enum):
    """Supported webhook event types."""

    # Session events
    SESSION_CREATED = "session.created"
    SESSION_EXPIRED = "session.expired"
    SESSION_DELETED = "session.deleted"

    # Message events
    MESSAGE_RECEIVED = "message.received"
    MESSAGE_PROCESSED = "message.processed"

    # File events
    FILE_UPLOADED = "file.uploaded"
    FILE_PROCESSED = "file.processed"
    FILE_DELETED = "file.deleted"

    # System events
    RATE_LIMIT_EXCEEDED = "rate_limit.exceeded"
    ERROR_OCCURRED = "error.occurred"
    HEALTH_CHECK_FAILED = "health.failed"

    # Analytics events
    QUOTA_WARNING = "quota.warning"
    QUOTA_EXCEEDED = "quota.exceeded"


# =============================================================================
# Event Payload
# =============================================================================

@dataclass
class WebhookPayload:
    """Payload structure for webhook events."""

    event: WebhookEvent
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    data: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        """Convert payload to dictionary."""
        return {
            "event": self.event.value if isinstance(self.event, WebhookEvent) else self.event,
            "timestamp": self.timestamp,
            "data": self.data,
            "metadata": self.metadata
        }

    def to_json(self) -> str:
        """Convert payload to JSON string."""
        return json.dumps(self.to_dict())


# =============================================================================
# Webhook Handler
# =============================================================================

class WebhookHandler:
    """
    Handles webhook registration and delivery.
    Supports multiple endpoints with retry logic.
    """

    def __init__(self, secret: Optional[str] = None):
        self.secret = secret or os.getenv("WEBHOOK_SECRET")
        self.endpoints: Dict[WebhookEvent, List[str]] = {}
        self.handlers: Dict[WebhookEvent, List[Callable]] = {}
        self.delivery_log: List[Dict] = []
        self._http_client: Optional[httpx.AsyncClient] = None

        # Configuration
        self.max_retries = 3
        self.retry_delay = 1.0  # seconds
        self.timeout = 30.0  # seconds

    async def initialize(self):
        """Initialize the HTTP client."""
        self._http_client = httpx.AsyncClient(
            timeout=self.timeout,
            follow_redirects=True
        )

    async def close(self):
        """Close the HTTP client."""
        if self._http_client:
            await self._http_client.aclose()

    def register_endpoint(self, event: WebhookEvent, url: str):
        """
        Register a URL to receive webhook for an event type.

        Args:
            event: The event type to subscribe to
            url: The URL to send webhooks to
        """
        if event not in self.endpoints:
            self.endpoints[event] = []
        if url not in self.endpoints[event]:
            self.endpoints[event].append(url)
            logger.info(f"Registered webhook endpoint for {event.value}: {url}")

    def unregister_endpoint(self, event: WebhookEvent, url: str):
        """Unregister a webhook endpoint."""
        if event in self.endpoints and url in self.endpoints[event]:
            self.endpoints[event].remove(url)
            logger.info(f"Unregistered webhook endpoint: {url}")

    def register_handler(self, event: WebhookEvent, handler: Callable):
        """
        Register a local handler function for an event.

        Args:
            event: The event type
            handler: Async function to handle the event
        """
        if event not in self.handlers:
            self.handlers[event] = []
        self.handlers[event].append(handler)

    async def emit(self, event: WebhookEvent, data: Dict = None, metadata: Dict = None):
        """
        Emit an event to all registered handlers and endpoints.

        Args:
            event: The event type
            data: Event-specific data
            metadata: Additional metadata
        """
        payload = WebhookPayload(
            event=event,
            data=data or {},
            metadata=metadata or {}
        )

        # Call local handlers
        await self._call_local_handlers(event, payload)

        # Send to registered endpoints
        await self._send_to_endpoints(event, payload)

    async def _call_local_handlers(self, event: WebhookEvent, payload: WebhookPayload):
        """Call registered local handlers for an event."""
        if event not in self.handlers:
            return

        for handler in self.handlers[event]:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(payload)
                else:
                    handler(payload)
            except Exception as e:
                logger.error(f"Error in webhook handler for {event.value}: {e}")

    async def _send_to_endpoints(self, event: WebhookEvent, payload: WebhookPayload):
        """Send webhook to all registered endpoints."""
        if event not in self.endpoints:
            return

        for url in self.endpoints[event]:
            asyncio.create_task(self._deliver_webhook(url, payload))

    async def _deliver_webhook(self, url: str, payload: WebhookPayload, attempt: int = 1):
        """
        Deliver a webhook to a specific endpoint with retry logic.

        Args:
            url: The endpoint URL
            payload: The webhook payload
            attempt: Current delivery attempt number
        """
        if not self._http_client:
            await self.initialize()

        headers = self._generate_headers(payload)

        for i in range(attempt, self.max_retries + 1):
            try:
                response = await self._http_client.post(
                    url,
                    content=payload.to_json(),
                    headers=headers
                )

                # Log delivery
                log_entry = {
                    "url": url,
                    "event": payload.event.value if isinstance(payload.event, WebhookEvent) else payload.event,
                    "timestamp": payload.timestamp,
                    "status_code": response.status_code,
                    "attempt": i,
                    "success": 200 <= response.status_code < 300
                }
                self.delivery_log.append(log_entry)

                if response.is_success:
                    logger.info(f"Webhook delivered successfully to {url}")
                    return

                logger.warning(f"Webhook delivery failed with status {response.status_code}")

            except httpx.TimeoutException:
                logger.warning(f"Webhook delivery timed out (attempt {i}/{self.max_retries})")
            except httpx.RequestError as e:
                logger.error(f"Webhook delivery error: {e}")

            # Wait before retry
            if i < self.max_retries:
                await asyncio.sleep(self.retry_delay * i)

        # All retries exhausted
        log_entry = {
            "url": url,
            "event": payload.event.value if isinstance(payload.event, WebhookEvent) else payload.event,
            "timestamp": payload.timestamp,
            "status_code": None,
            "attempt": self.max_retries,
            "success": False
        }
        self.delivery_log.append(log_entry)
        logger.error(f"Webhook delivery failed after {self.max_retries} attempts: {url}")

    def _generate_headers(self, payload: WebhookPayload) -> Dict[str, str]:
        """Generate headers for webhook delivery."""
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "PyBotchi-Webhook/1.0",
            "X-Webhook-Event": payload.event.value if isinstance(payload.event, WebhookEvent) else payload.event,
            "X-Webhook-Timestamp": payload.timestamp
        }

        # Add signature if secret is configured
        if self.secret:
            import time
            timestamp = str(int(time.time()))
            message = f"{timestamp}.{payload.to_json()}"
            signature = hmac.new(
                self.secret.encode(),
                message.encode(),
                hashlib.sha256
            ).hexdigest()

            headers["X-Webhook-Signature"] = signature
            headers["X-Webhook-Signature-Version"] = "1"

        return headers

    def get_delivery_log(self, limit: int = 100) -> List[Dict]:
        """Get recent webhook delivery log entries."""
        return self.delivery_log[-limit:]

    def clear_delivery_log(self):
        """Clear the delivery log."""
        self.delivery_log = []


# =============================================================================
# Global Webhook Handler Instance
# =============================================================================

_webhook_handler: Optional[WebhookHandler] = None


def get_webhook_handler() -> WebhookHandler:
    """Get or create the global webhook handler."""
    global _webhook_handler

    if _webhook_handler is None:
        _webhook_handler = WebhookHandler()
        asyncio.create_task(_webhook_handler.initialize())

    return _webhook_handler


async def emit_webhook(event: WebhookEvent, data: Dict = None, metadata: Dict = None):
    """
    Convenience function to emit a webhook event.

    Args:
        event: The event type
        data: Event data
        metadata: Additional metadata
    """
    handler = get_webhook_handler()
    await handler.emit(event, data, metadata)


# =============================================================================
# Webhook Event Helpers
# =============================================================================

async def emit_session_created(session_id: str, user_id: Optional[str] = None):
    """Emit session created event."""
    await emit_webhook(
        WebhookEvent.SESSION_CREATED,
        data={"session_id": session_id},
        metadata={"user_id": user_id}
    )


async def emit_message_processed(
    session_id: str,
    message_id: str,
    response_time_ms: float,
    tokens_used: int = 0
):
    """Emit message processed event."""
    await emit_webhook(
        WebhookEvent.MESSAGE_PROCESSED,
        data={
            "session_id": session_id,
            "message_id": message_id,
            "response_time_ms": response_time_ms,
            "tokens_used": tokens_used
        }
    )


async def emit_file_uploaded(session_id: str, filename: str, file_size: int):
    """Emit file uploaded event."""
    await emit_webhook(
        WebhookEvent.FILE_UPLOADED,
        data={
            "session_id": session_id,
            "filename": filename,
            "file_size": file_size
        }
    )


async def emit_rate_limit_exceeded(identifier: str, endpoint: str):
    """Emit rate limit exceeded event."""
    await emit_webhook(
        WebhookEvent.RATE_LIMIT_EXCEEDED,
        data={
            "identifier": identifier,
            "endpoint": endpoint
        }
    )


async def emit_error(error_type: str, error_message: str, context: Dict = None):
    """Emit error occurred event."""
    await emit_webhook(
        WebhookEvent.ERROR_OCCURRED,
        data={
            "error_type": error_type,
            "error_message": error_message,
            "context": context or {}
        }
    )
