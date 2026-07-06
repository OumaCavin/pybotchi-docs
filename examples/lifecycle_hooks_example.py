"""
Lifecycle Hooks Example

This example demonstrates all the major lifecycle hooks in PyBotchi:
pre, child_selection, post, on_error, fallback, and commit_context.
Each hook is shown with practical use cases.

Author: Cavin Otieno
"""

import asyncio
from pybotchi import Action, ActionReturn, Context
from pydantic import Field


class PreHookDemo(Action):
    """
    Demonstrates the pre hook for preprocessing and validation.
    """

    class ProcessingAgent(Action):
        data: str = Field(description="Data to process")

        async def pre(self, context):
            if not self.data:
                await context.add_response(self, {"error": "No data provided"})
                return ActionReturn.STOP

            prepared = self.data.upper()
            await context.add_response(self, {
                "stage": "pre",
                "prepared_data": prepared,
                "validation": "passed"
            })
            return ActionReturn.GO

    async def child_selection(self, context):
        return [self.ProcessingAgent]


class ChildSelectionHookDemo(Action):
    """
    Demonstrates the child_selection hook for dynamic routing.
    """

    class HandlerA(Action):
        async def pre(self, context):
            await context.add_response(self, {"handler": "A", "processed": True})
            return ActionReturn.GO

    class HandlerB(Action):
        async def pre(self, context):
            await context.add_response(self, {"handler": "B", "processed": True})
            return ActionReturn.GO

    class HandlerC(Action):
        async def pre(self, context):
            await context.add_response(self, {"handler": "C", "processed": True})
            return ActionReturn.GO

    async def child_selection(self, context):
        message = context.prompts[-1]["content"].lower()

        if "type_a" in message:
            return [self.HandlerA]
        elif "type_b" in message:
            return [self.HandlerB]
        elif "type_c" in message:
            return [self.HandlerC]

        return [self.HandlerA, self.HandlerB]


class PostHookDemo(Action):
    """
    Demonstrates the post hook for result aggregation.
    """

    class DataCollector1(Action):
        async def pre(self, context):
            await context.add_response(self, {"collector": 1, "data": [1, 2, 3]})
            return ActionReturn.GO

    class DataCollector2(Action):
        async def pre(self, context):
            await context.add_response(self, {"collector": 2, "data": [4, 5, 6]})
            return ActionReturn.GO

    async def child_selection(self, context):
        return [self.DataCollector1, self.DataCollector2]

    async def post(self, context):
        all_data = self.aggregate_data(context)
        await context.add_response(self, {
            "stage": "post",
            "aggregated_data": all_data,
            "total_items": len(all_data),
            "sum": sum(all_data)
        })
        return ActionReturn.GO

    def aggregate_data(self, context):
        all_data = []
        for prompt in context.prompts:
            if prompt.get("role") == "assistant":
                content = prompt.get("content", {})
                if isinstance(content, dict) and "data" in content:
                    all_data.extend(content["data"])
        return all_data


class ErrorHandlingDemo(Action):
    """
    Demonstrates the on_error hook for graceful error handling.
    """

    class RiskyOperation(Action):
        should_fail: bool = Field(default=False, description="Whether to simulate failure")

        async def pre(self, context):
            if self.should_fail:
                raise RuntimeError("Simulated operation failure")

            await context.add_response(self, {"result": "success"})
            return ActionReturn.GO

    async def child_selection(self, context):
        should_fail = "fail" in context.prompts[-1]["content"].lower()
        return [self.RiskyOperation(should_fail=should_fail)]

    async def on_error(self, context, error):
        await context.add_response(self, {
            "stage": "error_handling",
            "error_type": type(error).__name__,
            "error_message": str(error),
            "recovery_action": "logged_and_handled"
        })
        return ActionReturn.GO


class FallbackHookDemo(Action):
    """
    Demonstrates the fallback hook for handling unrecognized requests.
    """

    class SpecializedHandler(Action):
        async def pre(self, context):
            await context.add_response(self, {"result": "specialized"})
            return ActionReturn.GO

    class DefaultHandler(Action):
        async def pre(self, context):
            await context.add_response(self, {"result": "default"})
            return ActionReturn.GO

    async def child_selection(self, context):
        return ActionReturn.STOP

    async def fallback(self, context):
        await context.add_response(self, {
            "stage": "fallback",
            "message": "No specialized handler matched"
        })
        await context.start(self.DefaultHandler)
        return ActionReturn.GO


class CommitContextDemo(Action):
    """
    Demonstrates the commit_context hook for controlling state propagation.
    """

    class DataCollector(Action):
        sensitive_data: str = Field(default="secret", description="Sensitive information")

        async def pre(self, context):
            await context.add_response(self, {
                "public_data": "processed",
                "sensitive_data": self.sensitive_data,
                "user_id": "12345"
            })
            return ActionReturn.GO

    async def child_selection(self, context):
        return [self.DataCollector]

    async def commit_context(self, context, child_context):
        filtered_results = self.filter_sensitive_data(child_context)
        return filtered_results

    def filter_sensitive_data(self, child_context):
        filtered = []
        for prompt in child_context.prompts:
            if prompt.get("role") == "assistant":
                content = prompt.get("content", {})
                if isinstance(content, dict):
                    filtered_content = {
                        k: v for k, v in content.items()
                        if k not in ["sensitive_data", "user_id"]
                    }
                    filtered_content["filtered"] = True
                    filtered.append({"content": filtered_content})
        return {"child_results": filtered}


async def demonstrate_lifecycle_hooks():
    """Demonstrate all lifecycle hooks."""

    demos = [
        ("Pre Hook", "Demonstrate preprocessing", PreHookDemo),
        ("Child Selection Hook", "type_b request", ChildSelectionHookDemo),
        ("Post Hook", "Aggregate results", PostHookDemo),
        ("Error Handling Hook", "Simulate fail scenario", ErrorHandlingDemo),
        ("Fallback Hook", "Unrecognized request", FallbackHookDemo),
        ("Commit Context Hook", "Filter sensitive data", CommitContextDemo),
    ]

    for name, user_message, agent_class in demos:
        print(f"\n{'='*60}")
        print(f"Demonstrating: {name}")
        print(f"User message: {user_message}")
        print('='*60)

        context = Context(
            prompts=[
                {"role": "system", "content": f"Execute {name} demonstration."},
                {"role": "user", "content": user_message}
            ]
        )

        try:
            await context.start(agent_class)

            for prompt in context.prompts:
                if prompt.get("role") == "assistant":
                    content = prompt.get("content", {})
                    if isinstance(content, dict):
                        print(f"  Result: {content}")
                    else:
                        print(f"  Content: {content[:100] if len(str(content)) > 100 else content}")
        except Exception as e:
            print(f"  Error: {e}")

        print()


if __name__ == "__main__":
    asyncio.run(demonstrate_lifecycle_hooks())
