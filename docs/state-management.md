# State Management in PyBotchi

Author: Cavin Otieno

State management is a fundamental aspect of building robust multi-agent systems. PyBotchi provides a comprehensive state management system through the Context class, which serves as the central repository for all conversational and execution state. This guide provides an in-depth exploration of PyBotchi's state management capabilities, from basic concepts to advanced patterns.

## The Context Class

The Context class is the cornerstone of state management in PyBotchi. It acts as a universal container that holds all information relevant to an agent's execution, including conversation history, accumulated results, metadata, and references to the language model. Understanding the Context class is essential for building effective agent systems.

### Core Properties

The Context class exposes several key properties that provide access to different aspects of the execution state. The `prompts` property returns the complete conversation history as a list of message dictionaries, where each dictionary contains a role and content. This history includes system messages, user inputs, assistant responses, and tool calls, providing a comprehensive record of the interaction.

The `llm` property provides access to the underlying language model instance configured through the LLM.add() method. This enables agents to leverage the LLM for complex reasoning, text generation, or any other LLM-based operations during their execution.

### Adding Responses to State

The primary mechanism for updating state in PyBotchi is through the `add_response` method. When an Action completes its execution, it calls this method to add its results to the context. The method takes two parameters: the Action instance that generated the result and the result content itself.

```python
from pybotchi import Action, ActionReturn, Context
from pydantic import Field

class DataFetcher(Action):
    """Fetch data from external source."""

    data: str = Field(description="The fetched data content")

    async def pre(self, context):
        fetched_data = self.fetch_from_api()
        await context.add_response(self, fetched_data)
        return ActionReturn.GO

    def fetch_from_api(self):
        return "Sample data from API"
```

The accumulated responses are stored in the prompts list in execution order, enabling subsequent agents to access and build upon previous results. This sequential accumulation is fundamental to PyBotchi's approach to multi-agent orchestration.

## State Flow Mechanics

Understanding how state flows through a multi-agent system is crucial for building effective applications. PyBotchi implements a hierarchical state flow model where parent agents coordinate child agents, and state accumulates as agents complete their work.

### Parent-Child State Sharing

When a parent agent invokes child agents, all child agents share the same Context instance. This means that any state added by a child agent is immediately visible to the parent agent and to any subsequent child agents. This shared state model simplifies the implementation of complex workflows where multiple agents need to collaborate on a task.

The parent agent can access the complete state history, including all responses added by child agents, after the child execution completes. This enables sophisticated coordination patterns where the parent can make decisions based on the accumulated results of its children.

### State Isolation with commit_context

While the default behavior is to share state freely, PyBotchi provides the `commit_context` hook for controlling what information propagates between different levels of the agent hierarchy. This hook enables developers to implement selective data propagation, isolated execution contexts, and custom synchronization rules.

```python
class IsolatedAgent(Action):
    """An agent that isolates its child's state."""

    class ChildAgent(Action):
        async def pre(self, context):
            await context.add_response(self, "Child result")
            return ActionReturn.GO

    async def commit_context(self, context, child_context):
        # Only propagate specific data to parent
        return {
            "summary": "Operation completed successfully",
            "status": "success"
        }
```

## Practical State Management Patterns

This section explores practical patterns for managing state in real-world applications. These patterns address common challenges such as maintaining user session state, handling long-running workflows, and implementing error recovery.

### Pattern: Session State Management

In applications where user interactions span multiple requests, maintaining session state is essential. PyBotchi enables this through the ability to serialize and deserialize the Context object, allowing state to persist across request boundaries.

```python
from pybotchi import Context
import json

class SessionManager:
    """Manage user session state."""

    def __init__(self, storage_backend):
        self.storage = storage_backend

    async def load_session(self, user_id):
        serialized = self.storage.get(user_id)
        if serialized:
            data = json.loads(serialized)
            return Context(**data)
        return None

    async def save_session(self, user_id, context):
        serialized = json.dumps(context.model_dump())
        self.storage.set(user_id, serialized)
```

### Pattern: Stateful Aggregation

When multiple agents contribute to a single result, stateful aggregation patterns enable efficient collection and synthesis of distributed outputs. The parent agent can aggregate child results after all children complete their execution.

```python
class AggregationAgent(Action):
    """Aggregate results from multiple child agents."""

    class DataSource1(Action):
        data: str = Field(description="Data from source 1")

        async def pre(self, context):
            result = "Data from source 1"
            await context.add_response(self, result)
            return ActionReturn.GO

    class DataSource2(Action):
        data: str = Field(description="Data from source 2")

        async def pre(self, context):
            result = "Data from source 2"
            await context.add_response(self, result)
            return ActionReturn.GO

    async def post(self, context):
        prompts = context.prompts
        aggregated = self.combine_results(prompts)
        await context.add_response(self, aggregated)
        return ActionReturn.GO

    def combine_results(self, prompts):
        child_results = [p for p in prompts if p.get("role") == "assistant"]
        return " | ".join(r["content"] for r in child_results)
```

### Pattern: Error State Recovery

Robust applications must handle errors gracefully and maintain consistent state even when failures occur. PyBotchi's on_error hook enables developers to implement sophisticated error recovery strategies.

```python
class ResilientAgent(Action):
    """An agent that handles errors gracefully."""

    class RiskyOperation(Action):
        async def pre(self, context):
            try:
                result = self.perform_operation()
                await context.add_response(self, result)
            except Exception as e:
                await context.add_response(self, f"Error: {str(e)}")
            return ActionReturn.GO

    async def on_error(self, context, error):
        await context.add_response(self, {
            "status": "error",
            "message": str(error),
            "recovered": True
        })
        return ActionReturn.GO
```

## Best Practices

Effective state management requires careful consideration of several factors. This section outlines best practices for maintaining clean, efficient, and debuggable state management in PyBotchi applications.

### Keep State Focused

Each Action should add only the information necessary for downstream consumers. Avoid adding redundant data or information that will never be used. This keeps the state size manageable and simplifies debugging.

### Document State Schema

For complex applications, document the expected structure of state at each level. This documentation helps team members understand how information flows through the system and makes it easier to identify issues.

### Use Descriptive Keys

When adding structured data to the context, use descriptive, consistent keys. This makes it easier to access specific information and reduces the risk of naming conflicts between different agents.

## Performance Considerations

State management has direct implications for application performance. PyBotchi's state management is designed for efficiency, but developers should be aware of potential performance implications.

### State Size Management

Large state objects can impact performance, especially when serializing or transmitting context between distributed components. Regularly review the state and remove information that is no longer needed.

### Lazy Evaluation

When possible, defer expensive operations until their results are actually needed. This approach reduces unnecessary computation and keeps the system responsive.

## Conclusion

PyBotchi's state management system provides a powerful yet intuitive model for building multi-agent applications. By understanding the Context class, state flow mechanics, and practical patterns, developers can build sophisticated agent systems that maintain consistent, accessible state throughout their execution.
