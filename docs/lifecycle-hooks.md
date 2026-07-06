# PyBotchi Lifecycle Hooks Reference

Author: Cavin Otieno

Lifecycle hooks provide developers with fine-grained control over agent behavior at critical points in the execution pipeline. PyBotchi defines a comprehensive set of hooks that cover every stage of agent execution, from initialization through completion and error handling. This reference guide documents all available hooks and provides practical guidance for their use.

## Lifecycle Overview

The PyBotchi agent lifecycle consists of several distinct phases, each with corresponding hooks that can be overridden to customize behavior. Understanding this lifecycle is essential for building robust, well-controlled agent systems.

### Execution Flow

The typical execution flow proceeds through the following phases: pre-execution processing, child agent selection, child agent execution (recursive), post-processing, and context commitment. Each phase has associated hooks that execute at specific points, enabling developers to inject custom logic at precisely the right moment.

## Core Lifecycle Hooks

### Pre-Execution Hook

The pre hook executes before any child agents run, making it the ideal location for guardrails, validation, data gathering, and preprocessing tasks. This hook receives the context as a parameter and must return an ActionReturn value.

**Signature:**

```python
async def pre(self, context: Context) -> ActionReturn:
```

**Use Cases:**

- Validate input parameters before processing
- Gather additional data from external sources
- Implement authentication and authorization checks
- Set up resources needed for execution
- Transform input data into the format expected by child agents

**Example:**

```python
from pybotchi import Action, ActionReturn, Context
from pydantic import Field

class DataValidationAgent(Action):
    """Validate and prepare data for processing."""

    raw_data: str = Field(description="Raw input data")

    async def pre(self, context):
        if not self.validate_data(self.raw_data):
            await context.add_response(self, {"error": "Invalid data format"})
            return ActionReturn.STOP

        prepared_data = self.prepare_data(self.raw_data)
        await context.add_response(self, {"prepared_data": prepared_data})

        return ActionReturn.GO

    def validate_data(self, data):
        return len(data) > 0

    def prepare_data(self, data):
        return data.strip().lower()
```

### Child Selection Hook

The child_selection hook determines which child agents execute during the agent's turn. This hook receives the context and can return either ActionReturn.GO (execute all children), ActionReturn.STOP (execute no children), or a list of specific Action classes to execute.

**Signature:**

```python
async def child_selection(self, context: Context) -> ActionReturn | list[type[Action]]:
```

**Use Cases:**

- Implement conditional routing based on input content
- Select agents based on user preferences
- Dynamic agent selection based on runtime conditions
- Implement fallback behavior when no agents match

**Example:**

```python
class IntentRouter(Action):
    """Route to appropriate handlers based on intent."""

    class MathHandler(Action):
        async def pre(self, context):
            await context.add_response(self, "Math handled")
            return ActionReturn.GO

    class TextHandler(Action):
        async def pre(self, context):
            await context.add_response(self, "Text handled")
            return ActionReturn.GO

    async def child_selection(self, context):
        message = context.prompts[-1]["content"].lower()

        if any(term in message for term in ["calculate", "solve", "math"]):
            return [self.MathHandler]

        return [self.TextHandler]
```

### Post-Processing Hook

The post hook executes after all child agents complete their execution. This hook has access to the complete state accumulated during child execution, making it ideal for result aggregation, data persistence, and cleanup tasks.

**Signature:**

```python
async def post(self, context: Context) -> ActionReturn:
```

**Use Cases:**

- Aggregate results from multiple child agents
- Format and transform final output
- Persist data to storage systems
- Send notifications or trigger webhooks
- Clean up temporary resources

**Example:**

```python
class AggregationAgent(Action):
    """Aggregate results from child agents."""

    class Collector1(Action):
        async def pre(self, context):
            await context.add_response(self, "Data set 1 collected")
            return ActionReturn.GO

    class Collector2(Action):
        async def pre(self, context):
            await context.add_response(self, "Data set 2 collected")
            return ActionReturn.GO

    async def post(self, context):
        results = self.extract_results(context.prompts)
        summary = self.create_summary(results)

        await context.add_response(self, summary)
        await self.persist_results(summary)

        return ActionReturn.GO

    def extract_results(self, prompts):
        return [p["content"] for p in prompts if p.get("role") == "assistant"]

    def create_summary(self, results):
        return f"Aggregated {len(results)} results"

    async def persist_results(self, summary):
        pass
```

### Error Handling Hook

The on_error hook executes when an exception occurs during agent execution. This hook provides an opportunity to implement retry logic, log errors, or gracefully handle failures.

**Signature:**

```python
async def on_error(self, context: Context, error: Exception) -> ActionReturn:
```

**Use Cases:**

- Implement exponential backoff retry logic
- Log errors for debugging and monitoring
- Attempt fallback strategies
- Populate default values into state
- Send error notifications

**Example:**

```python
class ResilientAgent(Action):
    """Handle errors gracefully."""

    class RiskyOperation(Action):
        async def pre(self, context):
            result = self.attempt_operation()
            await context.add_response(self, result)
            return ActionReturn.GO

    async def on_error(self, context, error):
        error_info = {
            "error_type": type(error).__name__,
            "message": str(error),
            "handled": True
        }

        await context.add_response(self, error_info)

        if self.is_retryable(error):
            return ActionReturn.GO

        return ActionReturn.STOP

    def attempt_operation(self):
        raise RuntimeError("Operation failed")

    def is_retryable(self, error):
        return isinstance(error, TimeoutError)
```

### Fallback Hook

The fallback hook executes when no child agents are selected by the child_selection hook. This situation commonly occurs when the routing logic determines that none of the available handlers are appropriate for the current request.

**Signature:**

```python
async def fallback(self, context: Context) -> ActionReturn:
```

**Use Cases:**

- Handle unrecognized input gracefully
- Provide default responses
- Route to alternative handlers
- Collect information for future improvements

**Example:**

```python
class GracefulRouter(Action):
    """Handle unrecognized requests with fallback."""

    class SpecializedHandler(Action):
        async def pre(self, context):
            await context.add_response(self, "Specialized handling complete")
            return ActionReturn.GO

    async def child_selection(self, context):
        return ActionReturn.STOP

    async def fallback(self, context):
        await context.add_response(self, "Request not recognized, using default handling")

        message = context.prompts[-1]["content"]
        categorized = self.categorize_for_learning(message)

        await context.add_response(self, {"category": categorized})

        return ActionReturn.GO

    def categorize_for_learning(self, message):
        return "uncategorized"
```

### Context Control Hook

The commit_context hook controls how the agent's context merges with the parent execution context. This hook enables selective data propagation and custom synchronization rules.

**Signature:**

```python
async def commit_context(self, context: Context, child_context: Context) -> dict | Context | None:
```

**Return Values:**

- Return None to prevent any state from propagating to parent
- Return a dict to add specific data to parent's context
- Return a Context object to replace parent's context entirely

**Use Cases:**

- Implement data privacy by filtering sensitive information
- Create isolated execution contexts
- Aggregate and transform child results before propagating
- Control what information flows up the agent hierarchy

**Example:**

```python
class PrivacyAwareAgent(Action):
    """Control what information propagates to parent."""

    class DataCollector(Action):
        async def pre(self, context):
            await context.add_response(self, {
                "user_id": "12345",
                "email": "user@example.com",
                "action": "data_accessed"
            })
            return ActionReturn.GO

    async def commit_context(self, context, child_context):
        child_results = self.extract_sensitive_results(child_context.prompts)
        filtered = self.filter_pii(child_results)

        return {"analytics": filtered}

    def extract_sensitive_results(self, prompts):
        return [p for p in prompts if p.get("role") == "assistant"]

    def filter_pii(self, results):
        filtered = []
        for result in results:
            content = result.get("content", {})
            if isinstance(content, dict):
                content = {k: "***" if k == "email" else v for k, v in content.items()}
            filtered.append({"content": content})
        return filtered
```

## Extended Lifecycle Hooks

### MCP Pre-Execution Hook

The pre_mcp hook executes before MCP (Model Context Protocol) connections are established. This hook is used for MCP-specific setup such as authentication and configuration.

**Signature:**

```python
async def pre_mcp(self, context: Context) -> ActionReturn:
```

**Use Cases:**

- Set up MCP authentication tokens
- Configure MCP connection parameters
- Validate MCP server availability

### gRPC Pre-Execution Hook

The pre_grpc hook executes before gRPC connections are established for distributed execution. This hook enables authentication setup and connection configuration.

**Signature:**

```python
async def pre_grpc(self, context: Context) -> ActionReturn:
```

**Use Cases:**

- Set up gRPC credentials
- Configure authentication metadata
- Validate remote server availability

## Action Return Values

PyBotchi defines several ActionReturn values that control execution flow:

| Value | Description |
|-------|-------------|
| ActionReturn.GO | Continue execution, proceed to next phase |
| ActionReturn.STOP | Halt execution, skip remaining phases |
| list[Action] | Execute specified child agents only |

## Hook Execution Order

Hooks execute in the following order for a parent agent with children:

1. pre hook executes
2. child_selection hook determines which children to run
3. For each selected child (in order):
   - Child's complete lifecycle executes recursively
4. post hook executes
5. commit_context hook controls state propagation

If an error occurs at any point, the on_error hook executes before the agent returns.

## Best Practices

### Keep Hooks Focused

Each hook should have a single, well-defined responsibility. Complex logic should be delegated to helper methods or separate Action classes.

### Handle Errors Appropriately

Always implement the on_error hook for agents that interact with external systems. Proper error handling ensures graceful degradation and better user experience.

### Document Custom Behavior

When overriding hooks, add clear documentation explaining the purpose and expected behavior of the custom implementation.

### Test Edge Cases

Thoroughly test hook behavior with various inputs, including empty states, error conditions, and boundary cases.

## Conclusion

PyBotchi's lifecycle hooks provide a comprehensive framework for controlling agent behavior at every stage of execution. By understanding and effectively using these hooks, developers can build sophisticated agent systems that handle complex workflows, maintain consistent state, and gracefully handle errors and edge cases.
