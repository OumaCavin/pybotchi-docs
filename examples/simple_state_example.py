"""
Simple State Management Example

This example demonstrates basic state management in PyBotchi using the Context class.
The example shows how agents can add responses to the shared context and how subsequent
agents can access previously accumulated state.

Author: Cavin Otieno
"""

import asyncio
from pybotchi import Action, ActionReturn, Context, LLM
from pydantic import Field


class DataCollector(Action):
    """Collect data from a source and add to state."""

    source_name: str = Field(description="Name of the data source")

    async def pre(self, context):
        collected_data = self.fetch_data()
        await context.add_response(self, {
            "source": self.source_name,
            "data": collected_data,
            "timestamp": "2024-01-01T00:00:00Z"
        })
        return ActionReturn.GO

    def fetch_data(self):
        return f"Data from {self.source_name}"


class DataProcessor(Action):
    """Process collected data from state."""

    async def pre(self, context):
        previous_responses = self.get_previous_data(context)
        processed = self.process(previous_responses)
        await context.add_response(self, {
            "processed": True,
            "result": processed,
            "items_processed": len(previous_responses)
        })
        return ActionReturn.GO

    def get_previous_data(self, context):
        results = []
        for prompt in context.prompts:
            if prompt.get("role") == "assistant" and isinstance(prompt.get("content"), dict):
                results.append(prompt["content"])
        return results

    def process(self, data):
        return f"Processed {len(data)} items"


class MasterAgent(Action):
    """Master agent that coordinates data collection and processing."""

    class CollectStage(DataCollector):
        source_name: str = Field(default="Primary Source", description="Primary data source")

    class ProcessStage(DataProcessor):
        pass

    async def child_selection(self, context):
        return [self.CollectStage, self.ProcessStage]


async def demonstrate_state_management():
    """Demonstrate basic state management capabilities."""

    context = Context(
        prompts=[
            {
                "role": "system",
                "content": "You are coordinating a data collection and processing workflow."
            },
            {
                "role": "user",
                "content": "Collect data and process it."
            }
        ]
    )

    await context.start(MasterAgent)

    print("Final Context Prompts:")
    for i, prompt in enumerate(context.prompts):
        role = prompt.get("role", "unknown")
        content = prompt.get("content", "")
        if isinstance(content, dict):
            print(f"  [{i}] {role}: {content}")
        else:
            print(f"  [{i}] {role}: {content[:100]}...")

    return context


if __name__ == "__main__":
    asyncio.run(demonstrate_state_management())
