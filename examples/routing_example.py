"""
Routing Example

This example demonstrates PyBotchi's routing capabilities through the child_selection
hook. It shows various routing patterns including conditional routing, multi-path routing,
and fallback handling.

Author: Cavin Otieno
"""

import asyncio
from pybotchi import Action, ActionReturn, Context
from pydantic import Field


class ConditionalRouter(Action):
    """Route requests based on content type using conditional logic."""

    class HandleMath(Action):
        expression: str = Field(description="Mathematical expression")

        async def pre(self, context):
            try:
                result = eval(self.expression)
                await context.add_response(self, {
                    "type": "math_result",
                    "expression": self.expression,
                    "result": result
                })
            except Exception as e:
                await context.add_response(self, {
                    "type": "math_error",
                    "expression": self.expression,
                    "error": str(e)
                })
            return ActionReturn.GO

    class HandleTranslation(Action):
        text: str = Field(description="Text to translate")
        target_language: str = Field(description="Target language code")

        async def pre(self, context):
            translation = f"[{self.target_language}] {self.text}"
            await context.add_response(self, {
                "type": "translation",
                "original": self.text,
                "translated": translation,
                "language": self.target_language
            })
            return ActionReturn.GO

    class HandleSearch(Action):
        query: str = Field(description="Search query")

        async def pre(self, context):
            results = self.perform_search(self.query)
            await context.add_response(self, {
                "type": "search_results",
                "query": self.query,
                "results": results
            })
            return ActionReturn.GO

    async def child_selection(self, context):
        last_message = context.prompts[-1]["content"].lower()

        if any(term in last_message for term in ["calculate", "solve", "+", "-", "*", "/", "="]):
            return [self.HandleMath]

        if any(term in last_message for term in ["translate", "language", "spanish", "french", "german"]):
            return [self.HandleTranslation]

        if any(term in last_message for term in ["search", "find", "lookup", "where"]):
            return [self.HandleSearch]

        return ActionReturn.STOP

    def perform_search(self, query):
        return [f"Result for {query}", f"Another match for {query}"]


class MultiPathRouter(Action):
    """Route to multiple parallel paths based on request type."""

    class Authentication(Action):
        async def pre(self, context):
            await context.add_response(self, {
                "path": "authentication",
                "status": "completed",
                "user_id": "user_123"
            })
            return ActionReturn.GO

    class DataRetrieval(Action):
        async def pre(self, context):
            await context.add_response(self, {
                "path": "data_retrieval",
                "status": "completed",
                "records": 42
            })
            return ActionReturn.GO

    class Notification(Action):
        async def pre(self, context):
            await context.add_response(self, {
                "path": "notification",
                "status": "completed",
                "sent_to": "user_123"
            })
            return ActionReturn.GO

    async def child_selection(self, context):
        message = context.prompts[-1]["content"].lower()

        selected = []

        if any(term in message for term in ["login", "authenticate", "sign in"]):
            selected.append(self.Authentication)

        if any(term in message for term in ["get", "retrieve", "fetch", "data"]):
            selected.append(self.DataRetrieval)

        if any(term in message for term in ["notify", "alert", "send", "message"]):
            selected.append(self.Notification)

        return selected if selected else [self.Authentication]


class FallbackRouter(Action):
    """Router with fallback handling for unrecognized requests."""

    class SpecificHandler(Action):
        async def pre(self, context):
            await context.add_response(self, {
                "handler": "specific",
                "message": "Handled by specific handler"
            })
            return ActionReturn.GO

    class DefaultHandler(Action):
        async def pre(self, context):
            await context.add_response(self, {
                "handler": "default",
                "message": "Handled by default handler"
            })
            return ActionReturn.GO

    async def child_selection(self, context):
        message = context.prompts[-1]["content"].lower()

        if "specific" in message:
            return [self.SpecificHandler]

        return ActionReturn.STOP

    async def fallback(self, context):
        await context.add_response(self, {
            "router": "fallback",
            "message": "No specific handler matched"
        })
        await context.start(self.DefaultHandler)
        return ActionReturn.GO


async def demonstrate_routing():
    """Demonstrate various routing patterns."""

    test_cases = [
        ("Calculate 15 + 27", ConditionalRouter),
        ("Translate hello to Spanish", ConditionalRouter),
        ("Search for Python tutorials", ConditionalRouter),
        ("Login and fetch user data and notify admin", MultiPathRouter),
        ("Handle this unknown request", FallbackRouter),
    ]

    for user_message, router_class in test_cases:
        print(f"\n{'='*60}")
        print(f"Test: {user_message}")
        print('='*60)

        context = Context(
            prompts=[
                {"role": "system", "content": "Process the user request."},
                {"role": "user", "content": user_message}
            ]
        )

        await context.start(router_class)

        for prompt in context.prompts:
            if prompt.get("role") == "assistant" and isinstance(prompt.get("content"), dict):
                print(f"  Result: {prompt['content']}")


if __name__ == "__main__":
    asyncio.run(demonstrate_routing())
