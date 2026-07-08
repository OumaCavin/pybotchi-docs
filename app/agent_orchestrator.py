"""
Intent-Based Agent Orchestrator

This module implements the core orchestration logic using PyBotchi's action system.
The MainOrchestrator acts as a router that evaluates incoming requests and
dynamically dispatches them to the appropriate child actions based on intent detection.

Author: Cavin Otieno
Email: cavin.otieno012@gmail.com
"""

from io import BytesIO
from typing import List, Optional, Tuple
from pybotchi import Action, ActionReturn
from pydantic import Field
import asyncio
import re
import time

from .context import AgentSessionContext, ExtractedPDFData
from .processor import process_pdf_file, get_total_pages


# =============================================================================
# INTENT DETECTION CONFIGURATION
# =============================================================================

class IntentConfig:
    """
    Configuration for intent detection.

    This improves on fragile keyword matching by using:
    - Phrase-based patterns (more specific than single keywords)
    - Negation detection to avoid false positives
    - Confidence scoring for ambiguous cases
    """

    # PDF intent - phrase patterns (more specific than single words)
    PDF_PATTERNS = [
        r'\bpdf\b',
        r'\bupload\b',
        r'\bingest\b',
        r'\bread\s+(this|my|a|the)?\s*(pdf|document|file)\b',
        r'\bprocess\s+(this|a|my)?\s*(pdf|document|file)\b',
        r'\bextract\s+(text|from)\b',
        r'\banalyze\s+(this|my|a|the)?\s*(pdf|document)\b',
        r'\bdocument\s+(analysis|processing)\b',
        r'\bpage\s+\d+\b',  # "page 5"
        r'\bpages?\s+\d+\s*(to|-)\s*\d+\b',  # "pages 1 to 5"
    ]

    # Math intent - mathematical expressions and problem types
    MATH_PATTERNS = [
        r'\d+\s*[\+\-\*\/\^]\s*\d+',  # 2+3, 5*6, 2^3
        r'\d+\.?\d*\s*(square|cube|cube\s+root|sqrt)',
        r'\bsolve\s+(for|the)?\s*\w+',
        r'\bcalculate\b',
        r'\bcompute\b',
        r'\bequation\b',
        r'\balgebra\b',
        r'\bcalculus\b',
        r'\bgeometry\b',
        r'\barithmetic\b',
        r'\bstatistics\b',
        r'\bprobability\b',
        r'\bwhat\s+is\s+the\s+(sum|product|average|mean|median|total)\b',
        r'\bpercent(age)?\s+of\b',
        r'\d+\s*%\s+(of\s+)?\d+',  # 50% of 100
        r'\(\s*\d+\s*[\+\-\*\/]\s*\d+\s*\)',  # (2+3)
    ]

    # Negative patterns - phrases that indicate NOT a math question
    NEGATION_PATTERNS = [
        r"don't\s+want\s+to\s+calculate",
        r"don't\s+need\s+to\s+solve",
        r"don't\s+ask\s+(me|us)\s+math",
        r"not\s+a\s+math\s+question",
        r"not\s+interested\s+in\s+calculation",
        r"add\s+this\s+to\s+my\s+(todo|list|note)",
        r"add\s+to\s+(my|the)\s+(todo|list|note)",
        r"remind\s+me\s+to\b",
    ]

    # Phrases that might contain math symbols but aren't math questions
    FALSE_POSITIVE_PATTERNS = [
        r"\+\d{4,}",  # Phone numbers like +1234567890
        r"c\+\+",  # C++ programming
        r"\+\+",  # Increment operator
        r"\+\s*(me|you|us|them)",  # "plus me" in conversation
        r"e\s*\=\s*mc",  # Physics formula
        r"@\w+",  # Email addresses
        r"http",  # URLs
        r"^#\d+$",  # Hashtags
    ]

    # Confidence thresholds
    HIGH_CONFIDENCE_THRESHOLD = 0.8
    LOW_CONFIDENCE_THRESHOLD = 0.4

    @classmethod
    def count_matches(cls, text: str, patterns: List[str]) -> int:
        """Count how many patterns match in the text."""
        count = 0
        for pattern in patterns:
            if re.search(pattern, text, re.IGNORECASE):
                count += 1
        return count

    @classmethod
    def has_negation(cls, text: str) -> bool:
        """Check if the text contains negation patterns."""
        return cls.count_matches(text, cls.NEGATION_PATTERNS) > 0

    @classmethod
    def is_false_positive(cls, text: str) -> bool:
        """Check if the text matches false positive patterns."""
        return cls.count_matches(text, cls.FALSE_POSITIVE_PATTERNS) > 0


# =============================================================================
# CONVERSATION TRUNCATION
# =============================================================================

class ConversationTruncator:
    """
    Manages conversation history truncation to prevent token limit exhaustion.

    This addresses the issue where long conversation histories exceed the
    model's context window.
    """

    # Approximate tokens per character (conservative estimate)
    TOKENS_PER_CHAR = 4

    # Minimum messages to keep (system prompt + recent conversation)
    MIN_MESSAGES_TO_KEEP = 10

    # Maximum conversation history in tokens
    MAX_HISTORY_TOKENS = 100000  # Leave room for prompt

    @classmethod
    def estimate_tokens(cls, messages: List[dict]) -> int:
        """Estimate total tokens in conversation history."""
        total_chars = sum(
            len(msg.get("content", ""))
            for msg in messages
        )
        return total_chars // cls.TOKENS_PER_CHAR

    @classmethod
    def truncate_if_needed(cls, context: AgentSessionContext) -> bool:
        """
        Truncate conversation history if it exceeds the token limit.

        Args:
            context: The agent session context

        Returns:
            True if truncation occurred
        """
        messages = context.prompts
        current_tokens = cls.estimate_tokens(messages)

        if current_tokens <= cls.MAX_HISTORY_TOKENS:
            return False

        # Keep system prompt and recent messages
        system_prompt = messages[0] if messages else None
        remaining = messages[1:] if len(messages) > 1 else []

        # Calculate how many messages we can keep
        kept_messages = []
        kept_tokens = 0

        # Work backwards from the most recent messages
        for msg in reversed(remaining):
            msg_tokens = len(msg.get("content", "")) // cls.TOKENS_PER_CHAR

            if kept_tokens + msg_tokens <= cls.MAX_HISTORY_TOKENS - 5000:  # Safety margin
                kept_messages.insert(0, msg)
                kept_tokens += msg_tokens
            else:
                break

        # Ensure minimum messages
        if len(kept_messages) < cls.MIN_MESSAGES_TO_KEEP:
            kept_messages = remaining[-cls.MIN_MESSAGES_TO_KEEP:]

        # Rebuild context prompts
        if system_prompt:
            context.prompts = [system_prompt] + kept_messages
        else:
            context.prompts = kept_messages

        return True


# =============================================================================
# LLM RETRY LOGIC
# =============================================================================

class RetryableError(Exception):
    """Error that should trigger a retry."""
    pass


class NonRetryableError(Exception):
    """Error that should not be retried."""
    pass


async def call_llm_with_retry(
    llm,
    messages: List[dict],
    max_retries: int = 3,
    base_delay: float = 1.0
) -> str:
    """
    Call LLM with exponential backoff retry logic.

    Args:
        llm: The LLM instance
        messages: List of message dicts
        max_retries: Maximum number of retry attempts
        base_delay: Base delay between retries in seconds

    Returns:
        LLM response content

    Raises:
        NonRetryableError: If the error should not be retried
    """
    last_error = None

    for attempt in range(max_retries + 1):
        try:
            response = await llm.ainvoke(messages)
            return response.content
        except Exception as e:
            last_error = e
            error_str = str(e).lower()

            # Determine if retryable
            retryable_patterns = [
                "timeout",
                "rate limit",
                "429",
                "500",
                "502",
                "503",
                "connection",
                "network",
            ]

            is_retryable = any(pattern in error_str for pattern in retryable_patterns)

            if not is_retryable:
                raise NonRetryableError(f"Non-retryable error: {str(e)}")

            if attempt < max_retries:
                # Exponential backoff with jitter
                delay = base_delay * (2 ** attempt)
                import random
                delay *= (0.5 + random.random())  # Add jitter
                print(f"Retryable error, retrying in {delay:.2f}s (attempt {attempt + 1}/{max_retries})")
                await asyncio.sleep(delay)
            else:
                print(f"Max retries exceeded, giving up")

    raise last_error


# =============================================================================
# MAIN ORCHESTRATOR
# =============================================================================

class MainOrchestrator(Action):
    """
    Master router that identifies user intent and delegates to specialized tools.

    This orchestrator uses PyBotchi's child_selection hook to implement
    intelligent routing based on the user's input. It evaluates the message
    content to determine which specialized action should handle the request.

    Supported Intents:
    - PDF Processing: When user wants to upload, process, or analyze PDF files
    - Math Solving: When user asks mathematical questions or calculations
    - General Chat: For all other conversational requests
    """

    class PDFProcessor(Action):
        """
        Use this tool when the user wants to upload, process, ingest, analyze,
        or extract information from a PDF file.
        """

        async def pre(self, context: AgentSessionContext) -> ActionReturn:
            """
            Process the uploaded PDF file and add extracted data to context.

            This method extracts text from each page and stores the results
            in the context's files list. It also emits progress events
            through the WebSocket if available.
            """
            file_stream = self._file_stream

            if not file_stream:
                return ActionReturn.END

            total_pages = get_total_pages(file_stream)
            extracted_data = []

            # Reset stream position for actual processing
            file_stream.seek(0)

            # Process each page with progress tracking
            for i, page in enumerate(file_stream.pages):
                text = page.extract_text() or ""
                clean_text = text.replace("\n", " ").replace("  ", " ").strip()

                # Warn about empty pages (potential scanned images)
                if not clean_text.strip():
                    print(f"Warning: Page {i + 1} has no extractable text (may be a scanned image)")

                page_data = ExtractedPDFData(
                    page=i + 1,
                    text=clean_text,
                    source="in-memory-stream",
                    metadata={"source": "in-memory-stream", "has_content": bool(clean_text.strip())}
                )
                extracted_data.append(page_data)

                # Calculate and emit progress
                progress = (i + 1) / total_pages
                progress_message = f"Extracting page {i + 1} of {total_pages}"
                await context.send_progress("pdf_extraction", progress, progress_message)

            # Add extracted data to context
            context.add_file_data(extracted_data)

            # Final progress update
            await context.send_progress("pdf_extraction", 1.0, "PDF processing complete")

            return ActionReturn.GO

        def __init__(self, file_stream: BytesIO = None, **data):
            """
            Initialize the PDF processor with a file stream.

            The file_stream is stored as a PrivateAttr because BytesIO objects
            cannot be serialized by Pydantic. This is the correct usage of
            PrivateAttr - for truly internal state that should not appear
            in the model's schema or be serialized.
            """
            super().__init__(**data)
            self._file_stream = file_stream


    class MathSolver(Action):
        """
        Use this tool when the user asks mathematical questions, calculations,
        or needs help solving math problems. This includes arithmetic, algebra,
        geometry, calculus, statistics, or any quantitative reasoning tasks.
        """

        async def pre(self, context: AgentSessionContext) -> ActionReturn:
            """
            Solve mathematical problems based on the user's query.

            This action extracts the mathematical question from the conversation
            history, processes it, and generates a solution. The LLM handles
            the actual computation based on the mathematical expression.
            """
            # Check for conversation truncation needs
            was_truncated = ConversationTruncator.truncate_if_needed(context)
            if was_truncated:
                await context.send_progress("truncation", 0.5, "Conversation history was truncated due to length")

            messages = context.prompts
            files_context = context.get_files_context()

            # Build system prompt with math solving context
            system_prompt = {
                "role": "system",
                "content": f"""You are a precise mathematical assistant. Your task is to solve
mathematical problems accurately and provide clear step-by-step explanations.

Guidelines:
- Show all work and reasoning
- Be precise with calculations
- Provide the final answer clearly
- If a problem is ambiguous, state your assumptions

Document Context (if relevant):
{files_context}"""
            }

            full_text = ""

            if context.has_websocket():
                # Streaming path for WebSocket
                try:
                    async for chunk in context.llm.astream([system_prompt] + messages):
                        if chunk.content:
                            full_text += chunk.content
                            await context.websocket.send_json({
                                "type": "token",
                                "content": chunk.content
                            })
                    await context.websocket.send_json({"type": "done"})
                except Exception as e:
                    await context.websocket.send_json({
                        "type": "error",
                        "message": f"LLM streaming error: {str(e)}"
                    })
            else:
                # REST API path with retry
                try:
                    full_text = await call_llm_with_retry(
                        context.llm,
                        [system_prompt] + messages
                    )
                except NonRetryableError as e:
                    raise e  # Let it propagate
                except Exception as e:
                    # Wrap in custom error
                    raise Exception(f"LLM request failed: {str(e)}")

            context.full_response = full_text
            return ActionReturn.GO


    class StreamingChat(Action):
        """
        Use this tool for general conversation, summarizing, querying uploaded
        documents, or any request that doesn't match specialized tools.
        This is the default handler for most user interactions.
        """

        async def pre(self, context: AgentSessionContext) -> ActionReturn:
            """
            Handle general conversational requests.

            The user's message should already be in the conversation history
            (managed by the framework). This method retrieves it and generates
            an appropriate response grounded in any uploaded documents.
            """
            # Check for conversation truncation needs
            was_truncated = ConversationTruncator.truncate_if_needed(context)
            if was_truncated:
                await context.send_progress("truncation", 0.5, "Conversation history was truncated due to length")

            # Get file context for grounding
            files_context = context.get_files_context()

            # Build grounded system prompt
            system_prompt = {
                "role": "system",
                "content": f"""You are a helpful document assistant. You help users by:
- Answering questions about uploaded documents
- Summarizing content from files
- Providing insights based on document context

Document Context:
{files_context}

If documents are uploaded, use them to ground your answers. If no documents
are uploaded, respond based on general knowledge."""
            }

            messages = context.prompts
            full_text = ""

            if context.has_websocket():
                # WebSocket streaming path
                try:
                    async for chunk in context.llm.astream([system_prompt] + messages):
                        if chunk.content:
                            full_text += chunk.content
                            await context.websocket.send_json({
                                "type": "token",
                                "content": chunk.content
                            })
                    await context.websocket.send_json({"type": "done"})
                except Exception as e:
                    await context.websocket.send_json({
                        "type": "error",
                        "message": f"LLM streaming error: {str(e)}"
                    })
            else:
                # REST API path with retry
                try:
                    full_text = await call_llm_with_retry(
                        context.llm,
                        [system_prompt] + messages
                    )
                except NonRetryableError as e:
                    raise e  # Let it propagate
                except Exception as e:
                    # Wrap in custom error
                    raise Exception(f"LLM request failed: {str(e)}")

            context.full_response = full_text
            return ActionReturn.GO


    async def child_selection(self, context: AgentSessionContext) -> ActionReturn | List[type[Action]]:
        """
        Route the request to the appropriate action based on intent detection.

        This improved routing uses phrase patterns, negation detection, and
        false positive filtering to avoid misclassification.

        Args:
            context: The execution context containing conversation history

        Returns:
            ActionReturn.GO to execute all children sequentially,
            or a list of specific Action classes to execute
        """
        # Get the user's latest message from history
        user_message = ""
        for prompt in reversed(context.prompts):
            if prompt.get("role") == "user":
                user_message = prompt.get("content", "").lower()
                break

        if not user_message:
            return [self.StreamingChat]

        # Use improved intent detection
        intent = self._detect_intent(user_message)

        # Route based on detected intent
        if intent == "pdf":
            if hasattr(self, '_file_stream') and self._file_stream:
                return [self.PDFProcessor]
            # If no file stream but PDF intent, fall through to chat
            # (user might be asking about a previously uploaded file)

        elif intent == "math":
            return [self.MathSolver]

        # Default to general chat
        return [self.StreamingChat]

    def _detect_intent(self, message: str) -> str:
        """
        Detect user intent with improved accuracy.

        This method uses phrase patterns, negation detection, and
        false positive filtering to avoid common misclassification issues.

        Args:
            message: The user's message

        Returns:
            Intent category: "pdf", "math", or "chat"
        """
        # Check for negation patterns first
        if IntentConfig.has_negation(message):
            return "chat"

        # Check for PDF intent
        pdf_matches = IntentConfig.count_matches(message, IntentConfig.PDF_PATTERNS)
        if pdf_matches > 0:
            return "pdf"

        # Check for false positives before math
        if IntentConfig.is_false_positive(message):
            return "chat"

        # Check for math intent
        math_matches = IntentConfig.count_matches(message, IntentConfig.MATH_PATTERNS)

        # Require at least 2 matches for higher confidence
        if math_matches >= 2:
            return "math"

        # Single match is lower confidence - only use if no false positives
        if math_matches == 1:
            # Additional check: is it likely a math question?
            # Require specific math indicators
            strong_math_indicators = [
                r'\d+\s*[\+\-\*\/\^]\s*\d+',
                r'\bsolve\s+',
                r'\bcalculate\s+',
                r'\bwhat\s+is\s+the\s+(sum|product|average|total)\b',
                r'\d+\.?\d*\s*%',
            ]
            if IntentConfig.count_matches(message, strong_math_indicators) > 0:
                return "math"

        return "chat"


    def __init__(self, file_stream: BytesIO = None, **data):
        """
        Initialize the orchestrator with optional file stream for PDF processing.

        Args:
            file_stream: Optional BytesIO stream containing PDF data
            **data: Additional Pydantic model data
        """
        super().__init__(**data)
        self._file_stream = file_stream


def detect_intent(message: str) -> str:
    """
    Utility function to detect user intent from a message.

    This is a standalone version for use outside the orchestrator.

    Args:
        message: The user's input message

    Returns:
        Intent category: "pdf", "math", or "chat"
    """
    message_lower = message.lower()

    # Use the orchestrator's improved detection
    config = IntentConfig()

    if config.has_negation(message_lower):
        return "chat"

    if config.count_matches(message_lower, config.PDF_PATTERNS) > 0:
        return "pdf"

    if config.is_false_positive(message_lower):
        return "chat"

    math_matches = config.count_matches(message_lower, config.MATH_PATTERNS)
    if math_matches >= 2:
        return "math"

    return "chat"
