# PyBotchi State and Routing Documentation

Comprehensive documentation of the PyBotchi framework's native capabilities for state management and intelligent routing, created by Cavin Otieno.

## Overview

PyBotchi is a deterministic, intent-based AI agent orchestrator that enables developers to build scalable multi-agent systems. This documentation focuses specifically on the framework's state management and routing capabilities, providing detailed explanations and practical examples.

## Core Architecture

The PyBotchi framework is built on three fundamental classes that work together to enable sophisticated agent orchestration:

- **Action**: The central agent class with a defined lifecycle for intent detection and execution logic
- **Context**: The universal container for conversational state, metadata, and execution context
- **LLM**: The singleton client for managing model connections

This minimal architecture ensures extreme speed and efficiency while maintaining maximum flexibility for customization.

## State Management

State management in PyBotchi is handled through the Context class, which serves as the central repository for all conversational and execution state. The Context class provides a robust mechanism for maintaining, accessing, and manipulating state throughout the agent lifecycle.

### Context Class Capabilities

The Context class acts as a universal container that manages prompts, which represent the conversation history. When an agent executes, its results are added to the context, creating a comprehensive record of the entire interaction flow. This design enables agents to maintain awareness of previous actions and their outcomes, facilitating complex multi-step reasoning chains.

### Adding Responses to State

The `add_response` method is the primary mechanism for updating state within PyBotchi. When an Action completes its execution, it can add results to the context using this method. The context maintains these responses in sequence, allowing subsequent agents to access and build upon previous results. This sequential nature of state accumulation is fundamental to PyBotchi's approach to multi-agent orchestration.

```python
from pybotchi import Action, ActionReturn, Context
from pydantic import Field

class MathProblem(Action):
    """Solve math problems."""

    answer: str = Field(description="The answer to the math problem")

    async def pre(self, context):
        await context.add_response(self, self.answer)
        return ActionReturn.GO
```

### Accessing State Information

State access in PyBotchi is straightforward through the Context object's properties. The `prompts` property provides direct access to the entire conversation history, enabling agents to examine previous interactions and results. The `llm` property grants access to the underlying language model, allowing agents to leverage the LLM for complex reasoning tasks or to generate responses based on accumulated state.

### State Flow in Multi-Agent Systems

In multi-agent systems, state flows through a hierarchical structure where parent agents coordinate child agents. Each child agent adds its results to the shared context, creating a cumulative state that represents the collective work of all participating agents. This design ensures that all agents in the hierarchy have access to the same foundational state while maintaining clear boundaries between different levels of the agent hierarchy.

## Routing Capabilities

Routing in PyBotchi is achieved through the `child_selection` lifecycle hook, which determines which child agents should execute based on the current context and state. This hook provides developers with fine-grained control over agent selection, enabling sophisticated routing logic that can range from simple conditional flows to complex AI-driven routing decisions.

### Child Selection Hook

The child_selection hook is invoked during the agent execution lifecycle to determine which child agents will participate in processing the current request. This hook receives the context as a parameter, providing access to all accumulated state and the original user input. The hook can return one of several values depending on the desired routing behavior.

When the hook returns `ActionReturn.GO`, all child agents execute in sequence. When it returns `ActionReturn.STOP`, no child agents execute. For selective execution, the hook can return a list of specific child agent classes to execute, enabling dynamic routing based on runtime conditions.

### Traditional Control Flow Routing

The simplest form of routing uses traditional Python control flow constructs such as if-else statements. This approach is ideal for deterministic routing scenarios where the selection logic can be expressed as straightforward conditional logic. For example, an agent might route requests based on detected intent keywords, content type, or user preferences stored in the context.

```python
from pybotchi import Action, ActionReturn
from pydantic import Field

class IntentRouter(Action):
    """Route requests based on detected intent."""

    class ProcessMath(MathProblem):
        pass

    class Translate(Translation):
        pass

    async def child_selection(self, context):
        prompts = context.prompts
        last_user_message = prompts[-1]["content"].lower()

        if any(keyword in last_user_message for keyword in ["calculate", "solve", "math"]):
            return [self.ProcessMath]
        elif any(keyword in last_user_message for keyword in ["translate", "language", "filipino"]):
            return [self.Translate]

        return [self.ProcessMath, self.Translate]
```

### Dynamic Agent Selection

Beyond traditional control flow, PyBotchi supports dynamic agent selection based on runtime conditions. This enables agents to adapt their routing behavior based on factors such as user history, system load, or availability of specialized capabilities. The dynamic nature of this routing approach makes it suitable for building responsive, context-aware agent systems.

## Lifecycle Hooks for State and Routing

PyBotchi provides a comprehensive set of lifecycle hooks that enable fine-grained control over agent behavior at every stage of execution. These hooks are designed to be overridable, allowing developers to customize any aspect of the agent lifecycle while maintaining the framework's core abstractions.

### Pre-Execution Hook

The pre hook executes before any child agents run, making it ideal for guardrails, validation, data gathering, and preprocessing tasks. This hook can modify the context state before child agents execute, enabling advanced preprocessing workflows such as retrieval-augmented generation (RAG) or knowledge graph lookups.

### Child Selection Hook

The child_selection hook determines which child agents execute, as described in the routing section above. This hook is the primary mechanism for implementing routing logic and can leverage any aspect of the current context to make routing decisions.

### Post-Processing Hook

The post hook executes after all child agents complete, providing an opportunity for result consolidation, data persistence, cleanup, and logging. This hook can access the complete state accumulated during child agent execution, enabling sophisticated post-processing workflows.

### Error Handling Hook

The on_error hook handles exceptions that occur during agent execution. This hook can implement retry mechanisms, custom error handling, logging, and alerts. For systems that require graceful degradation, the on_error hook can populate fallback values into the context state.

### Fallback Hook

The fallback hook executes when no child agent is selected by the child_selection hook. This situation occurs when the routing logic determines that none of the available child agents should handle the current request. The fallback hook can implement default behaviors, process text content results, or route to alternative handlers.

### Context Control Hook

The commit_context hook controls how the agent's context merges with the main execution context. This enables selective data propagation, isolated execution contexts, and custom synchronization rules. For complex multi-agent systems, this hook is essential for managing state boundaries between different agent hierarchies.

## Nested Architectures

PyBotchi supports nested agent architectures where agents can contain child agents, which can in turn contain their own child agents. This nesting capability enables the creation of sophisticated hierarchical agent systems that can handle complex, multi-level tasks.

### Deep Nesting for Complex Workflows

Deep nesting allows developers to decompose complex tasks into manageable hierarchical structures. At each level, the parent agent coordinates its child agents, accumulating their results into the shared context. This approach promotes separation of concerns while maintaining coherent state management across the entire system.

```python
class ComplexAgent(Action):
    """A complex agent with nested sub-agents."""

    class DataProcessing(Action):
        """Process input data."""

        class ValidateData(Action):
            pass

        class TransformData(Action):
            pass

    class Analysis(Action):
        """Analyze processed data."""

        class GenerateInsights(Action):
            pass

        class CreateSummary(Action):
            pass
```

### State Management in Nested Systems

In nested systems, state flows upward through the hierarchy as child agents complete their work. Each level of the hierarchy has access to the accumulated state from all subordinate levels, enabling sophisticated cross-cutting analysis and decision-making. The commit_context hook at each level provides control over what information propagates upward.

## Execution Patterns

PyBotchi supports multiple execution patterns that determine how child agents run in relation to each other.

### Sequential Execution

By default, child agents execute sequentially, with each agent completing before the next begins. This pattern is suitable for workflows where the output of one agent feeds into the input of the next, ensuring deterministic execution order.

### Concurrent Execution

For parallel workloads, PyBotchi supports concurrent execution through the `__concurrent__` attribute. When enabled, child agents execute in parallel, maximizing throughput for independent tasks. This pattern is ideal for scenarios where multiple independent operations can proceed simultaneously.

```python
class ParallelAgent(Action):
    """An agent that executes children concurrently."""

    __concurrent__ = True

    class Task1(Action):
        pass

    class Task2(Action):
        pass
```

## Graph Visualization

PyBotchi includes built-in graph visualization capabilities that generate Mermaid diagrams representing the agent hierarchy. This visualization helps developers understand the structure of their agent systems and debug routing logic.

```python
from pybotchi import graph

async def visualize_graph():
    agent_graph = await graph(MultiAgent)
    print(agent_graph.flowchart())
```

## Getting Started

To start building with PyBotchi's state and routing capabilities, explore the examples directory in this repository. Each example demonstrates a specific aspect of state management or routing, from simple single-agent workflows to complex multi-agent systems.

## Documentation Structure

- **State Management**: Detailed guide to using the Context class for state management
- **Routing**: In-depth exploration of child_selection and routing patterns
- **Lifecycle Hooks**: Comprehensive reference for all lifecycle hooks
- **Examples**: Practical code examples demonstrating state and routing in action

## Author

Cavin Otieno - AI Agent Systems Developer

## Resources

- [PyBotchi Official Documentation](https://amadolid.github.io/pybotchi)
- [PyBotchi GitHub Repository](https://github.com/amadolid/pybotchi)
- [PyBotchi PyPI Package](https://pypi.org/project/pybotchi/)

## License

This documentation is provided under the Apache-2.0 license, matching the PyBotchi framework itself.
