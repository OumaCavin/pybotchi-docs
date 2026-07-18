"""
Conversation Search Module

Provides full-text search capabilities across conversation history.

Author: Cavin Otieno
Email: cavin.otieno012@gmail.com
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import re


@dataclass
class SearchResult:
    """Represents a single search result."""
    session_id: str
    message_index: int
    role: str
    content: str
    matched_text: str
    relevance_score: float
    context_before: str = ""
    context_after: str = ""


class ConversationSearch:
    """
    Full-text search engine for conversation history.

    Features:
    - Keyword search
    - Case-insensitive matching
    - Relevance scoring
    - Context extraction (surrounding messages)
    - Fuzzy matching for typos
    """

    def __init__(self):
        # Inverted index for fast lookup
        self._word_index: Dict[str, List[Tuple[str, int]]] = {}
        # Store normalized content for searching
        self._sessions: Dict[str, List[Dict]] = {}

    def index_session(self, session_id: str, messages: List[Dict]) -> int:
        """
        Index a session's messages for searching.

        Args:
            session_id: The session identifier
            messages: List of message dictionaries with 'role' and 'content'

        Returns:
            Number of messages indexed
        """
        # Store messages
        self._sessions[session_id] = messages

        # Build inverted index
        indexed_count = 0
        for idx, msg in enumerate(messages):
            content = msg.get("content", "").lower()
            if not content:
                continue

            # Extract words
            words = re.findall(r'\b\w+\b', content)
            for word in set(words):
                if word not in self._word_index:
                    self._word_index[word] = []
                self._word_index[word].append((session_id, idx))

            indexed_count += 1

        return indexed_count

    def remove_session(self, session_id: str) -> bool:
        """Remove a session from the search index."""
        if session_id not in self._sessions:
            return False

        # Remove from sessions
        del self._sessions[session_id]

        # Rebuild index (simple approach)
        self._rebuild_index()

        return True

    def _rebuild_index(self) -> None:
        """Rebuild the inverted index after session removal."""
        self._word_index.clear()
        for session_id, messages in self._sessions.items():
            for idx, msg in enumerate(messages):
                content = msg.get("content", "").lower()
                if not content:
                    continue
                words = re.findall(r'\b\w+\b', content)
                for word in set(words):
                    if word not in self._word_index:
                        self._word_index[word] = []
                    self._word_index[word].append((session_id, idx))

    def search(
        self,
        query: str,
        session_id: Optional[str] = None,
        max_results: int = 20,
        include_context: int = 1
    ) -> List[SearchResult]:
        """
        Search for messages matching the query.

        Args:
            query: Search query string
            session_id: Optional session filter
            max_results: Maximum number of results to return
            include_context: Number of messages before/after to include

        Returns:
            List of SearchResult objects ranked by relevance
        """
        if not query:
            return []

        query_lower = query.lower()
        query_words = set(re.findall(r'\b\w+\b', query_lower))

        # Find matching documents
        candidate_matches: Dict[Tuple[str, int], int] = {}

        for word in query_words:
            if word in self._word_index:
                for session_id_idx, msg_idx in self._word_index[word]:
                    if session_id and session_id_idx != session_id:
                        continue
                    candidate_matches[(session_id_idx, msg_idx)] = (
                        candidate_matches.get((session_id_idx, msg_idx), 0) + 1
                    )

        # Score and rank results
        results = []
        for (sess_id, msg_idx), match_count in candidate_matches.items():
            messages = self._sessions.get(sess_id, [])
            if msg_idx >= len(messages):
                continue

            msg = messages[msg_idx]
            content = msg.get("content", "")
            content_lower = content.lower()

            # Calculate relevance score
            score = self._calculate_score(query_words, content_lower, match_count)

            # Extract context
            context_before, context_after = self._extract_context(
                messages, msg_idx, include_context
            )

            # Extract matched text snippet
            matched_text = self._extract_snippet(content, query_lower)

            results.append(SearchResult(
                session_id=sess_id,
                message_index=msg_idx,
                role=msg.get("role", "unknown"),
                content=content,
                matched_text=matched_text,
                relevance_score=score,
                context_before=context_before,
                context_after=context_after
            ))

        # Sort by relevance score
        results.sort(key=lambda r: r.relevance_score, reverse=True)

        return results[:max_results]

    def _calculate_score(
        self,
        query_words: set,
        content: str,
        match_count: int
    ) -> float:
        """Calculate relevance score for a match."""
        score = 0.0

        # Base score from word matches
        score += match_count * 10

        # Bonus for exact phrase match
        if all(word in content for word in query_words):
            score += 20

        # Bonus for phrase in order
        query_phrase = " ".join(query_words)
        if query_phrase in content:
            score += 30

        # Normalize by content length
        word_count = len(content.split())
        if word_count > 0:
            score *= (100 / (100 + word_count))

        return round(score, 2)

    def _extract_snippet(
        self,
        content: str,
        query: str,
        snippet_length: int = 150
    ) -> str:
        """Extract a relevant snippet around the match."""
        content_lower = content.lower()
        query_words = query.split()

        # Find first occurrence of any query word
        first_pos = len(content)
        for word in query_words:
            pos = content_lower.find(word)
            if pos != -1 and pos < first_pos:
                first_pos = pos

        if first_pos == len(content):
            # No match found, return beginning
            return content[:snippet_length] + ("..." if len(content) > snippet_length else "")

        # Extract snippet around match
        start = max(0, first_pos - 50)
        end = min(len(content), first_pos + snippet_length - 50)

        snippet = content[start:end]
        if start > 0:
            snippet = "..." + snippet
        if end < len(content):
            snippet = snippet + "..."

        return snippet

    def _extract_context(
        self,
        messages: List[Dict],
        msg_idx: int,
        context_size: int
    ) -> Tuple[str, str]:
        """Extract surrounding messages as context."""
        context_before = []
        context_after = []

        # Messages before
        for i in range(max(0, msg_idx - context_size), msg_idx):
            msg = messages[i]
            role = msg.get("role", "unknown")
            content = msg.get("content", "")[:100]  # Truncate
            context_before.append(f"[{role}]: {content}")

        # Messages after
        for i in range(msg_idx + 1, min(len(messages), msg_idx + context_size + 1)):
            msg = messages[i]
            role = msg.get("role", "unknown")
            content = msg.get("content", "")[:100]  # Truncate
            context_after.append(f"[{role}]: {content}")

        return "\n".join(context_before), "\n".join(context_after)

    def get_indexed_sessions(self) -> List[str]:
        """Get list of indexed session IDs."""
        return list(self._sessions.keys())

    def get_stats(self) -> Dict:
        """Get search index statistics."""
        return {
            "indexed_sessions": len(self._sessions),
            "total_messages": sum(len(msgs) for msgs in self._sessions.values()),
            "indexed_words": len(self._word_index)
        }


# Global search instance
conversation_search = ConversationSearch()
