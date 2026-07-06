# Routing in PyBotchi

Author: Cavin Otieno

Routing is the mechanism by which agents determine which child agents should execute based on the current context and state. PyBotchi provides a flexible routing system through the child_selection lifecycle hook, enabling developers to implement everything from simple conditional logic to sophisticated AI-driven routing decisions. This guide explores PyBotchi's routing capabilities in depth.

## Understanding Child Selection

The child_selection hook is invoked during the agent execution lifecycle to determine which child agents will participate in processing the current request. This hook receives the context as a parameter, providing complete access to all accumulated state and the original user input.

### Hook Signature

The child_selection hook has the following signature:

```python
async def child_selection(self, context: Context) -> ActionReturn | list[type[Action]]:
```

The hook can return either an ActionReturn value or a list of specific Action classes. This dual return type provides maximum flexibility for implementing different routing strategies.

### Return Values

When returning ActionReturn.GO, all declared child agents execute in sequence. When returning ActionReturn.STOP, no child agents execute, and the agent completes immediately. When returning a list of Action classes, only the specified agents execute, enabling selective execution based on runtime conditions.

## Basic Routing Patterns

This section covers fundamental routing patterns that address common use cases. These patterns form the foundation for more sophisticated routing strategies.

### Conditional Routing

Conditional routing uses traditional control flow statements to select child agents based on specific conditions. This pattern is ideal for deterministic routing scenarios where the selection logic can be expressed as straightforward boolean conditions.

```python
from pybotchi import Action, ActionReturn, Context
from pydantic import Field

class QueryRouter(Action):
    """Route queries based on content type."""

    class HandleMath(Action):
        expression: str = Field(description="Math expression to evaluate")

        async def pre(self, context):
            result = eval(self.expression)
            await context.add_response(self, f"Result: {result}")
            return ActionReturn.GO

    class HandleTranslation(Action):
        text: str = Field(description="Text to translate")
        target_language: str = Field(description="Target language")

        async def pre(self, context):
            translation = f"[{self.target_language}] {self.text}"
            await context.add_response(self, translation)
            return ActionReturn.GO

    class HandleSearch(Action):
        query: str = Field(description="Search query")

        async def pre(self, context):
            results = self.perform_search(self.query)
            await context.add_response(self, results)
            return ActionReturn.GO

    async def child_selection(self, context):
        prompts = context.prompts
        last_message = prompts[-1]["content"].lower()

        if any(term in last_message for term in ["calculate", "solve", "equation", "+", "-", "*", "/"]):
            return [self.HandleMath]
        elif any(term in last_message for term in ["translate", "language", "spanish", "french"]):
            return [self.HandleTranslation]
        elif any(term in last_message for term in ["search", "find", "lookup"]):
            return [self.HandleSearch]

        return ActionReturn.STOP

    def perform_search(self, query):
        return f"Search results for: {query}"
```

### Sequential Default Routing

When you want all child agents to execute in sequence, simply return ActionReturn.GO or omit the child_selection override entirely. By default, all declared children execute in the order they are defined.

```python
class SequentialAgent(Action):
    """An agent that executes all children sequentially."""

    class Step1(Action):
        async def pre(self, context):
            await context.add_response(self, "Step 1 completed")
            return ActionReturn.GO

    class Step2(Action):
        async def pre(self, context):
            await context.add_response(self, "Step 2 completed")
            return ActionReturn.GO

    class Step3(Action):
        async def pre(self, context):
            await context.add_response(self, "Step 3 completed")
            return ActionReturn.GO
```

## Advanced Routing Patterns

Beyond basic conditional routing, PyBotchi supports sophisticated routing strategies that leverage the full power of the context and language model capabilities.

### LLM-Driven Routing

For complex routing decisions that require understanding intent or content semantics, you can leverage the language model to drive routing. The context's llm property provides direct access to the configured model.

```python
from pybotchi import Action, ActionReturn, Context

class IntelligentRouter(Action):
    """Route requests based on LLM-analyzed intent."""

    class AnalyzeSentiment(Action):
        async def pre(self, context):
            await context.add_response(self, "Sentiment analysis complete")
            return ActionReturn.GO

    class ExtractEntities(Action):
        async def pre(self, context):
            await context.add_response(self, "Entity extraction complete")
            return ActionReturn.GO

    class GenerateSummary(Action):
        async def pre(self, context):
            await context.add_response(self, "Summary generation complete")
            return ActionReturn.GO

    async def child_selection(self, context):
        last_message = context.prompts[-1]["content"]

        routing_prompt = f"""Analyze this message and determine which actions to take.
        Available actions: analyze_sentiment, extract_entities, generate_summary

        Message: {last_message}

        Respond with a JSON array of action names to execute."""

        response = await context.llm.ainvoke(routing_prompt)
        content = response.content.lower()

        selected = []
        if "sentiment" in content:
            selected.append(self.AnalyzeSentiment)
        if "entity" in content:
            selected.append(self.ExtractEntities)
        if "summar" in content:
            selected.append(self.GenerateSummary)

        return selected if selected else [self.GenerateSummary]
```

### Dynamic Agent Selection

Dynamic routing enables agents to adapt their behavior based on runtime conditions such as system load, user preferences, or availability of specialized capabilities.

```python
class AdaptiveRouter(Action):
    """Route based on runtime conditions."""

    class FastPath(Action):
        async def pre(self, context):
            await context.add_response(self, "Fast path executed")
            return ActionReturn.GO

    class ComprehensivePath(Action):
        async def pre(self, context):
            await context.add_response(self, "Comprehensive processing executed")
            return ActionReturn.GO

    class FallbackPath(Action):
        async def pre(self, context):
            await context.add_response(self, "Fallback path executed")
            return ActionReturn.GO

    def __init__(self):
        super().__init__()
        self.use_fast_path = True

    async def child_selection(self, context):
        if self.use_fast_path and self.check_conditions():
            return [self.FastPath]

        if self.check_data_quality(context):
            return [self.ComprehensivePath]

        return [self.FallbackPath]

    def check_conditions(self):
        return True

    def check_data_quality(self, context):
        return True
```

### Multi-Stage Routing

Complex applications often require multi-stage routing where initial selection determines subsequent options. PyBotchi's nested architecture naturally supports this pattern.

```python
class MultiStageRouter(Action):
    """Router with multiple stages of decision making."""

    class CategoryRouter(Action):
        class HandleTechnical(Action):
            class CodeAnalysis(Action):
                async def pre(self, context):
                    await context.add_response(self, "Code analyzed")
                    return ActionReturn.GO

            class Documentation(Action):
                async def pre(self, context):
                    await context.add_response(self, "Documentation generated")
                    return ActionReturn.GO

        class HandleBusiness(Action):
            class ReportGeneration(Action):
                async def pre(self, context):
                    await context.add_response(self, "Report generated")
                    return ActionReturn.GO

            class DataAnalysis(Action):
                async def pre(self, context):
                    await context.add_response(self, "Data analyzed")
                    return ActionReturn.GO

        async def child_selection(self, context):
            message = context.prompts[-1]["content"].lower()

            if any(term in message for term in ["code", "bug", "function", "class"]):
                return [self.HandleTechnical]
            return [self.HandleBusiness]

    async def child_selection(self, context):
        return [self.CategoryRouter]
```

## Routing with State Awareness

Effective routing often depends on accumulated state from previous interactions. PyBotchi's shared context model enables routing decisions based on the complete execution history.

### State-Dependent Routing

```python
class StateAwareRouter(Action):
    """Route based on accumulated state."""

    class InitialProcessor(Action):
        async def pre(self, context):
            await context.add_response(self, {"stage": "initial", "data": "processed"})
            return ActionReturn.GO

    class RefinedProcessor(Action):
        async def pre(self, context):
            await context.add_response(self, {"stage": "refined", "data": "processed"})
            return ActionReturn.GO

    class FinalProcessor(Action):
        async def pre(self, context):
            await context.add_response(self, {"stage": "final", "data": "completed"})
            return ActionReturn.GO

    async def child_selection(self, context):
        stages = [p["content"]["stage"] for p in context.prompts
                  if isinstance(p.get("content"), dict) and "stage" in p.get("content", {})]

        if "initial" not in stages:
            return [self.InitialProcessor]
        elif "refined" not in stages:
            return [self.RefinedProcessor]
        else:
            return [self.FinalProcessor]
```

## Error Handling in Routing

Robust routing implementations must handle edge cases and errors gracefully. The fallback hook provides a mechanism for handling situations where no child agent is selected.

### Fallback Routing

```python
class RobustRouter(Action):
    """Router with comprehensive fallback handling."""

    class SpecificHandler1(Action):
        async def pre(self, context):
            await context.add_response(self, "Handled by specific handler 1")
            return ActionReturn.GO

    class SpecificHandler2(Action):
        async def pre(self, context):
            await context.add_response(self, "Handled by specific handler 2")
            return ActionReturn.GO

    class DefaultHandler(Action):
        async def pre(self, context):
            await context.add_response(self, "Handled by default handler")
            return ActionReturn.GO

    async def child_selection(self, context):
        message = context.prompts[-1]["content"].lower()

        if "type1" in message:
            return [self.SpecificHandler1]
        elif "type2" in message:
            return [self.SpecificHandler2]

        return ActionReturn.STOP

    async def fallback(self, context):
        await context.add_response(self, "No specific handler matched, using default")
        await context.start(self.DefaultHandler)
        return ActionReturn.GO
```

## Performance Optimization

Routing decisions should be efficient to avoid adding unnecessary latency to request processing. Consider the following optimization strategies.

### Early Exit Patterns

When routing conditions can be evaluated quickly, use early exit patterns to avoid unnecessary processing.

```python
async def child_selection(self, context):
    message = context.prompts[-1]["content"]

    if self.is_urgent(message):
        return [self.UrgentHandler]

    if self.is_simple_query(message):
        return [self.SimpleHandler]

    return [self.ComprehensiveHandler]
```

### Caching Routing Decisions

For deterministic routing scenarios, consider caching routing decisions to avoid repeated computation.

## Conclusion

PyBotchi's routing system provides a powerful and flexible foundation for implementing sophisticated agent orchestration logic. From simple conditional routing to AI-driven intent detection, the framework supports a wide range of patterns suitable for various application requirements. By understanding these routing mechanisms and their interaction with PyBotchi's state management system, developers can build intelligent, responsive multi-agent applications.
