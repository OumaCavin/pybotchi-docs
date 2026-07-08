"""
Intent-Based Agent Orchestrator

This module implements the core orchestration logic using PyBotchi's action system.
The MainOrchestrator acts as a router that evaluates incoming requests and
dynamically dispatches them to the appropriate child actions based on intent detection.

Author: Cavin Otieno
Email: cavin.otieno012@gmail.com
"""

from io import BytesIO
from typing import List, Optional
from pybotchi import Action, ActionReturn
from pydantic import Field
import asyncio
import re

from .context import AgentSessionContext, ExtractedPDFData
from .processor import process_pdf_file, get_total_pages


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

                page_data = ExtractedPDFData(
                    page=i + 1,
                    text=clean_text,
                    source="in-memory-stream",
                    metadata={"source": "in-memory-stream"}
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
                async for chunk in context.llm.astream([system_prompt] + messages):
                    if chunk.content:
                        full_text += chunk.content
                        await context.websocket.send_json({
                            "type": "token",
                            "content": chunk.content
                        })
                await context.websocket.send_json({"type": "done"})
            else:
                # REST API path
                response = await context.llm.ainvoke([system_prompt] + messages)
                full_text = response.content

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
                async for chunk in context.llm.astream([system_prompt] + messages):
                    if chunk.content:
                        full_text += chunk.content
                        await context.websocket.send_json({
                            "type": "token",
                            "content": chunk.content
                        })
                await context.websocket.send_json({"type": "done"})
            else:
                # REST API path
                response = await context.llm.ainvoke([system_prompt] + messages)
                full_text = response.content

            context.full_response = full_text
            return ActionReturn.GO


    async def child_selection(self, context: AgentSessionContext) -> ActionReturn | List[type[Action]]:
        """
        Route the request to the appropriate action based on intent detection.

        This is the core routing logic that evaluates the user's message
        and determines which specialized action should handle the request.
        The routing is based on keyword matching and intent patterns.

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

        # Intent detection patterns
        pdf_keywords = [
            "pdf", "upload", "file", "document", "extract", "page",
            "ingest", "process file", "read pdf"
        ]

        math_keywords = [
            "calculate", "solve", "math", "equation", "algebra",
            "calculus", "geometry", "arithmetic", "plus", "minus",
            "multiply", "divide", "percent", "square root", "^", "+",
            "-", "*", "/", "=", "what is", "compute"
        ]

        # Check for PDF-related intent
        if any(keyword in user_message for keyword in pdf_keywords):
            if hasattr(self, '_file_stream') and self._file_stream:
                return [self.PDFProcessor]

        # Check for math-related intent
        if any(keyword in user_message for keyword in math_keywords):
            # Verify it looks like a math question
            math_patterns = [
                r'\d+\s*[\+\-\*\/\^]\s*\d+',  # Basic arithmetic
                r'solve\s+', r'calculate\s+', r'compute\s+',
                r'what\s+is\s+\d+', r'equation', r'=\s*\?',
            ]
            if any(re.search(pattern, user_message) for pattern in math_patterns):
                return [self.MathSolver]

        # Default to general chat
        return [self.StreamingChat]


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

    Args:
        message: The user's input message

    Returns:
        Intent category: "pdf", "math", or "chat"
    """
    message_lower = message.lower()

    pdf_keywords = ["pdf", "upload", "file", "document", "extract", "page"]
    math_keywords = ["calculate", "solve", "math", "equation", "+", "-", "*", "/"]

    if any(kw in message_lower for kw in pdf_keywords):
        return "pdf"
    if any(kw in message_lower for kw in math_keywords):
        return "math"

    return "chat"
