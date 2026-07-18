"""
Usage Analytics Module

Tracks and stores usage metrics for monitoring and billing purposes.

Author: Cavin Otieno
Email: cavin.otieno012@gmail.com
"""

import time
from typing import Dict, List, Optional
from datetime import datetime, timezone
from dataclasses import dataclass, field
from collections import defaultdict
import threading


@dataclass
class UsageMetric:
    """Represents a single usage metric event."""
    timestamp: datetime
    session_id: str
    event_type: str  # "chat", "pdf_upload", "token_used"
    tokens_used: int = 0
    pages_processed: int = 0
    response_time_ms: float = 0.0
    success: bool = True
    error_message: Optional[str] = None


@dataclass
class SessionStats:
    """Aggregated statistics for a session."""
    session_id: str
    total_requests: int = 0
    total_tokens: int = 0
    total_pages_processed: int = 0
    total_response_time_ms: float = 0.0
    failed_requests: int = 0
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_activity: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    event_types: Dict[str, int] = field(default_factory=lambda: defaultdict(int))


class UsageAnalytics:
    """
    In-memory usage analytics tracker.

    Tracks metrics for:
    - Token usage per request and session
    - Response times
    - Request counts by type
    - Error rates
    - PDF pages processed

    Thread-safe implementation for concurrent access.
    """

    def __init__(self):
        self._metrics: List[UsageMetric] = []
        self._session_stats: Dict[str, SessionStats] = {}
        self._global_stats: Dict[str, int] = defaultdict(int)
        self._lock = threading.Lock()
        self._request_start_times: Dict[str, float] = {}

    def start_request(self, session_id: str, event_type: str) -> str:
        """
        Mark the start of a request for timing.

        Returns a request_id that should be passed to end_request.
        """
        request_id = f"{session_id}:{time.time()}"
        self._request_start_times[request_id] = time.time()
        return request_id

    def end_request(
        self,
        request_id: str,
        session_id: str,
        event_type: str,
        tokens_used: int = 0,
        pages_processed: int = 0,
        success: bool = True,
        error_message: Optional[str] = None
    ) -> None:
        """Record the completion of a request with metrics."""
        start_time = self._request_start_times.pop(request_id, None)
        response_time_ms = (time.time() - start_time) * 1000 if start_time else 0.0

        metric = UsageMetric(
            timestamp=datetime.now(timezone.utc),
            session_id=session_id,
            event_type=event_type,
            tokens_used=tokens_used,
            pages_processed=pages_processed,
            response_time_ms=response_time_ms,
            success=success,
            error_message=error_message
        )

        with self._lock:
            self._metrics.append(metric)
            self._update_session_stats(session_id, event_type, tokens_used, pages_processed, response_time_ms, success)
            self._update_global_stats(event_type, tokens_used, pages_processed, success)

    def _update_session_stats(
        self,
        session_id: str,
        event_type: str,
        tokens_used: int,
        pages_processed: int,
        response_time_ms: float,
        success: bool
    ) -> None:
        """Update session-level statistics."""
        if session_id not in self._session_stats:
            self._session_stats[session_id] = SessionStats(session_id=session_id)

        stats = self._session_stats[session_id]
        stats.total_requests += 1
        stats.total_tokens += tokens_used
        stats.total_pages_processed += pages_processed
        stats.total_response_time_ms += response_time_ms
        stats.last_activity = datetime.now(timezone.utc)
        stats.event_types[event_type] += 1

        if not success:
            stats.failed_requests += 1

    def _update_global_stats(
        self,
        event_type: str,
        tokens_used: int,
        pages_processed: int,
        success: bool
    ) -> None:
        """Update global statistics."""
        self._global_stats["total_requests"] += 1
        self._global_stats["total_tokens"] += tokens_used
        self._global_stats["total_pages"] += pages_processed
        self._global_stats[f"requests_{event_type}"] += 1
        if not success:
            self._global_stats["failed_requests"] += 1

    def get_session_stats(self, session_id: str) -> Optional[Dict]:
        """Get statistics for a specific session."""
        with self._lock:
            if session_id not in self._session_stats:
                return None

            stats = self._session_stats[session_id]
            return {
                "session_id": stats.session_id,
                "total_requests": stats.total_requests,
                "total_tokens": stats.total_tokens,
                "total_pages_processed": stats.total_pages_processed,
                "avg_response_time_ms": (
                    stats.total_response_time_ms / stats.total_requests
                    if stats.total_requests > 0 else 0
                ),
                "failed_requests": stats.failed_requests,
                "success_rate": (
                    (stats.total_requests - stats.failed_requests) / stats.total_requests * 100
                    if stats.total_requests > 0 else 100.0
                ),
                "event_types": dict(stats.event_types),
                "created_at": stats.created_at.isoformat(),
                "last_activity": stats.last_activity.isoformat()
            }

    def get_global_stats(self) -> Dict:
        """Get global aggregated statistics."""
        with self._lock:
            total_requests = self._global_stats.get("total_requests", 0)
            return {
                "total_requests": total_requests,
                "total_tokens": self._global_stats.get("total_tokens", 0),
                "total_pages_processed": self._global_stats.get("total_pages", 0),
                "failed_requests": self._global_stats.get("failed_requests", 0),
                "success_rate": (
                    (total_requests - self._global_stats.get("failed_requests", 0)) / total_requests * 100
                    if total_requests > 0 else 100.0
                ),
                "chat_requests": self._global_stats.get("requests_chat", 0),
                "pdf_uploads": self._global_stats.get("requests_pdf", 0),
                "active_sessions": len(self._session_stats)
            }

    def get_recent_metrics(self, limit: int = 100) -> List[Dict]:
        """Get the most recent metrics."""
        with self._lock:
            recent = self._metrics[-limit:] if len(self._metrics) > limit else self._metrics
            return [
                {
                    "timestamp": m.timestamp.isoformat(),
                    "session_id": m.session_id[:8] + "...",  # Mask for privacy
                    "event_type": m.event_type,
                    "tokens_used": m.tokens_used,
                    "pages_processed": m.pages_processed,
                    "response_time_ms": round(m.response_time_ms, 2),
                    "success": m.success
                }
                for m in reversed(recent)
            ]

    def clear_old_metrics(self, hours: int = 24) -> int:
        """Clear metrics older than specified hours. Returns count of removed metrics."""
        cutoff = datetime.now(timezone.utc).timestamp() - (hours * 3600)
        with self._lock:
            original_count = len(self._metrics)
            self._metrics = [
                m for m in self._metrics
                if m.timestamp.timestamp() > cutoff
            ]
            return original_count - len(self._metrics)


# Global analytics instance
usage_analytics = UsageAnalytics()
