"""
Semantic Intent-Based Agent Orchestrator

This module implements the core orchestration logic using PyBotchi's action system.
The MainOrchestrator uses LLM-based semantic routing to dynamically select the
appropriate child action based on the user's intent.

Author: Cavin Otieno
Email: cavin.otieno012@gmail.com
"""

from io import BytesIO
from typing import List, Optional, Dict, Any
from pybotchi import Action, ActionReturn
import asyncio
import re

from .context import AgentSessionContext, ExtractedPDFData


# =============================================================================
# SEMANTIC ROUTING CONFIGURATION
# =============================================================================

class SemanticRouter:
    """
    LLM-based semantic routing for intelligent action selection.

    Instead of fragile keyword matching, this uses an LLM to classify
    the user's intent based on the conversation context.
    """

    # System prompt for intent classification
    ROUTING_PROMPT = """You are an intent classification assistant. Given a user's message,
classify it into exactly one of these categories:

1. "math" - User is asking mathematical questions, calculations, or solving equations
2. "chat" - General conversation, document queries, summarization, or anything else

Rules:
- "what is 2+2" or "solve x+5=10" -> math
- "explain this document" or "what did we discuss" -> chat
- "calculate my expenses" -> math
- "summarize the PDF I uploaded" -> chat

Respond with ONLY the category name, nothing else.
"""

    @classmethod
    async def classify_intent(cls, llm, messages: List[dict]) -> str:
        """
        Use LLM to classify user intent.

        Args:
            llm: The LLM instance
            messages: Conversation history

        Returns:
            Intent category: "math" or "chat"
        """
        # Extract user message
        user_message = ""
        for msg in reversed(messages):
            if msg.get("role") == "user":
                user_message = msg.get("content", "")
                break

        if not user_message:
            return "chat"

        try:
            response = await llm.ainvoke([
                {"role": "system", "content": cls.ROUTING_PROMPT},
                {"role": "user", "content": f"Classify this message: {user_message}"}
            ])

            intent = response.content.strip().lower()

            # Validate response
            if intent in ["math", "chat"]:
                return intent

            # Default to chat for unknown responses
            return "chat"

        except Exception as e:
            print(f"Intent classification failed: {e}, defaulting to chat")
            return "chat"


# =============================================================================
# CONVERSATION TRUNCATION
# =============================================================================

class ConversationTruncator:
    """
    Manages conversation history truncation to prevent token limit exhaustion.
    """

    TOKENS_PER_CHAR = 4
    MIN_MESSAGES_TO_KEEP = 10
    MAX_HISTORY_TOKENS = 100000

    @classmethod
    def estimate_tokens(cls, messages: List[dict]) -> int:
        """Estimate total tokens in conversation history."""
        total_chars = sum(len(msg.get("content", "")) for msg in messages)
        return total_chars // cls.TOKENS_PER_CHAR

    @classmethod
    def truncate_if_needed(cls, context: AgentSessionContext) -> bool:
        """Truncate conversation history if it exceeds the token limit."""
        messages = context.prompts
        current_tokens = cls.estimate_tokens(messages)

        if current_tokens <= cls.MAX_HISTORY_TOKENS:
            return False

        system_prompt = messages[0] if messages else None
        remaining = messages[1:] if len(messages) > 1 else []

        kept_messages = []
        kept_tokens = 0

        for msg in reversed(remaining):
            msg_tokens = len(msg.get("content", "")) // cls.TOKENS_PER_CHAR
            if kept_tokens + msg_tokens <= cls.MAX_HISTORY_TOKENS - 5000:
                kept_messages.insert(0, msg)
                kept_tokens += msg_tokens
            else:
                break

        if len(kept_messages) < cls.MIN_MESSAGES_TO_KEEP:
            kept_messages = remaining[-cls.MIN_MESSAGES_TO_KEEP:]

        if system_prompt:
            context.prompts = [system_prompt] + kept_messages
        else:
            context.prompts = kept_messages

        return True


# =============================================================================
# LLM RETRY LOGIC
# =============================================================================

async def call_llm_with_retry(
    llm,
    messages: List[dict],
    max_retries: int = 3,
    base_delay: float = 1.0
) -> str:
    """Call LLM with exponential backoff retry logic."""
    last_error = None

    for attempt in range(max_retries + 1):
        try:
            response = await llm.ainvoke(messages)
            return response.content
        except Exception as e:
            last_error = e
            error_str = str(e).lower()

            retryable_patterns = [
                "timeout", "rate limit", "429", "500", "502",
                "503", "connection", "network",
            ]

            is_retryable = any(pattern in error_str for pattern in retryable_patterns)

            if not is_retryable:
                raise Exception(f"LLM request failed: {str(e)}")

            if attempt < max_retries:
                delay = base_delay * (2 ** attempt)
                import random
                delay *= (0.5 + random.random())
                print(f"Retryable error, retrying in {delay:.2f}s (attempt {attempt + 1}/{max_retries})")
                await asyncio.sleep(delay)

    raise last_error


# =============================================================================
# CHILD ACTIONS
# =============================================================================

class MathSolver(Action):
    """
    Action for mathematical problem solving.

    Use this when the user asks mathematical questions, calculations,
    or needs help solving math problems.
    """

    async def pre(self, context: AgentSessionContext) -> ActionReturn:
        """Solve mathematical problems based on user query."""
        # Check for conversation truncation
        ConversationTruncator.truncate_if_needed(context)

        messages = context.prompts
        files_context = context.get_files_context()

        # Build system prompt with math solving guardrails
        system_prompt = {
            "role": "system",
            "content": f"""You are a precise mathematical assistant. Your task is to solve
mathematical problems accurately and provide clear step-by-step explanations.

IMPORTANT GUARDRAILS:
- Only solve actual mathematical problems
- If the query is not a math question, politely clarify that you specialize in math
- Show all work and reasoning clearly
- Be precise with calculations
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
            except Exception as e:
                raise Exception(f"LLM request failed: {str(e)}")

        # Store response in context
        context.full_response = full_text

        # Append response to message history (CRITICAL: enables agent to remember)
        context.prompts.append({
            "role": "assistant",
            "content": full_text
        })

        return ActionReturn.END


class StreamingChat(Action):
    """
    Default action for general conversation.

    Use this for document queries, summarization, general chat,
    and any request that doesn't require specialized tools.
    """

    async def pre(self, context: AgentSessionContext) -> ActionReturn:
        """Handle general conversational requests."""
        # Check for conversation truncation
        ConversationTruncator.truncate_if_needed(context)

        messages = context.prompts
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
            except Exception as e:
                raise Exception(f"LLM request failed: {str(e)}")

        # Store response in context
        context.full_response = full_text

        # Append response to message history (CRITICAL: enables agent to remember)
        context.prompts.append({
            "role": "assistant",
            "content": full_text
        })

        return ActionReturn.END


# =============================================================================
# MAIN ORCHESTRATOR - Uses PyBotchi built-in children pattern
# =============================================================================

class MainOrchestrator(Action):
    """
    Master orchestrator using PyBotchi's built-in child action pattern.

    This orchestrator declares its children as class attributes, letting
    PyBotchi handle the execution flow. It uses LLM-based semantic routing
    via child_selection to dynamically select the appropriate action.

    Note: PDF processing is handled separately by the /upload-pdf endpoint,
    not by this orchestrator. This follows the Single Responsibility Principle.
    """

    # Declare children using PyBotchi's built-in pattern
    math_solver: MathSolver = None
    streaming_chat: StreamingChat = None

    async def child_selection(self, context: AgentSessionContext) -> ActionReturn | List[type[Action]]:
        """
        LLM-based semantic routing to select the appropriate action.

        Uses SemanticRouter to classify intent, then returns the
        corresponding child action class.

        Args:
            context: The execution context containing conversation history

        Returns:
            The Action class to execute based on detected intent
        """
        try:
            # Use LLM for semantic intent classification
            intent = await SemanticRouter.classify_intent(
                context.llm,
                context.prompts
            )

            if intent == "math":
                return [MathSolver]

            # Default to general chat
            return [StreamingChat]
        except Exception as e:
            # Log error and default to chat on routing failure
            print(f"Routing error: {e}, defaulting to StreamingChat")
            return [StreamingChat]

    async def post(self, context: AgentSessionContext) -> ActionReturn:
        """
        Post-execution hook for unified state management.

        This hook runs after child actions complete and ensures:
        1. Response is stored in full_response (for REST API)
        2. Response is appended to prompts (for conversation memory)
        3. Both REST and WebSocket use the same state buffer

        Args:
            context: The execution context

        Returns:
            ActionReturn.END to stop execution
        """
        try:
            # Ensure response is in full_response buffer (unified state)
            if context.full_response is None:
                # Check if any child action stored a response
                for msg in reversed(context.prompts):
                    if msg.get("role") == "assistant":
                        context.full_response = msg.get("content", "")
                        break

            return ActionReturn.END
        except Exception as e:
            # On error, set a fallback response
            print(f"Post-execution error: {e}")
            if context.full_response is None:
                context.full_response = "An error occurred during processing."
            return ActionReturn.END


# =============================================================================
# STANDALONE PDF PROCESSOR (Not part of MainOrchestrator)
# =============================================================================

class PDFProcessor:
    """
    Standalone PDF processor for the /upload-pdf endpoint.

    This is NOT part of MainOrchestrator's routing because PDF processing
    is triggered explicitly by the dedicated /upload-pdf endpoint,
    not by intent-based routing.
    """

    @staticmethod
    async def process_pdf(
        file_stream: BytesIO,
        context: AgentSessionContext
    ) -> int:
        """
        Process a PDF file and store extracted data in context.

        This method is idempotent - running it multiple times with the
        same file will produce the same result.

        Args:
            file_stream: BytesIO stream containing PDF data
            context: AgentSessionContext to store extracted data

        Returns:
            Number of pages processed
        """
        from pypdf import PdfReader
        from pypdf.errors import PdfReadError

        try:
            # Reset stream position
            file_stream.seek(0)

            reader = PdfReader(file_stream)

            # Check if PDF is encrypted
            if reader.is_encrypted:
                try:
                    reader.decrypt("")
                except Exception:
                    raise ValueError("PDF is password-protected. Please provide an unprotected PDF.")

            total_pages = len(reader.pages)
            extracted_data = []

            # Process each page with progress tracking
            for i, page in enumerate(reader.pages):
                try:
                    text = page.extract_text() or ""
                    clean_text = text.replace("\n", " ").replace("  ", " ").strip()
                except Exception as e:
                    print(f"Warning: Failed to extract text from page {i+1}: {e}")
                    clean_text = ""

                page_data = ExtractedPDFData(
                    page=i + 1,
                    text=clean_text,
                    source="in-memory-stream",
                    metadata={
                        "source": "in-memory-stream",
                        "has_content": bool(clean_text.strip()),
                        "processed_at": str(context.prompts[0]) if context.prompts else None
                    }
                )
                extracted_data.append(page_data)

                # Send progress
                progress = (i + 1) / total_pages
                try:
                    await context.send_progress(
                        "pdf_extraction",
                        progress,
                        f"Extracting page {i + 1} of {total_pages}"
                    )
                except Exception as e:
                    # Non-critical: WebSocket might not be connected
                    print(f"Warning: Could not send progress: {e}")

            # Add to context (idempotent - extends list)
            context.add_file_data(extracted_data)

            # Final progress update
            try:
                await context.send_progress("pdf_extraction", 1.0, "PDF processing complete")
            except Exception:
                pass  # Non-critical

            return len(extracted_data)

        except ValueError:
            raise  # Re-raise validation errors
        except PdfReadError as e:
            raise ValueError(f"Invalid or corrupted PDF: {str(e)}")
        except Exception as e:
            raise RuntimeError(f"PDF processing failed: {str(e)}")


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def detect_intent(message: str) -> str:
    """
    Simple keyword-based intent detection (fallback).

    Used when LLM-based classification is not available.
    """
    message_lower = message.lower()

    # Math indicators
    math_keywords = [
        "calculate", "solve", "math", "equation", "+", "-", "*", "/",
        "algebra", "calculus", "geometry", "arithmetic", "percent"
    ]

    if any(kw in message_lower for kw in math_keywords):
        # Avoid false positives
        false_positives = ["plus", "c++", "email", "http"]
        if not any(fp in message_lower for fp in false_positives):
            return "math"

    return "chat"
