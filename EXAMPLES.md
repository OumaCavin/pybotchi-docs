# Examples Index

Author: Cavin Otieno

This directory contains practical examples demonstrating PyBotchi's state management and routing capabilities. Each example is designed to be runnable and self-contained.

## Available Examples

### State Management Examples

| File | Description |
|------|-------------|
| `simple_state_example.py` | Basic state management with Context class |

This example demonstrates how agents can add responses to the shared context and how subsequent agents can access previously accumulated state. It shows the fundamental pattern of state accumulation in multi-agent systems.

### Routing Examples

| File | Description |
|------|-------------|
| `routing_example.py` | Conditional routing, multi-path routing, and fallback handling |

This example demonstrates various routing patterns including conditional routing based on message content, multi-path routing that selects multiple handlers, and fallback handling for unrecognized requests.

### Architecture Examples

| File | Description |
|------|-------------|
| `nested_architecture_example.py` | Hierarchical agent structures with multiple levels |
| `concurrent_execution_example.py` | Sequential vs concurrent execution patterns |

These examples demonstrate how to build complex agent hierarchies with nested structures and how to leverage concurrent execution for improved performance.

### Lifecycle Examples

| File | Description |
|------|-------------|
| `lifecycle_hooks_example.py` | All major lifecycle hooks: pre, child_selection, post, on_error, fallback, commit_context |

This comprehensive example demonstrates each lifecycle hook with practical use cases.

## Running the Examples

All examples can be run directly using Python:

```bash
python examples/<filename>.py
```

Each example includes a `demonstrate_<filename>` async function that can be executed to see the example in action.

## Prerequisites

To run the examples, ensure you have:

- Python 3.12 or higher
- PyBotchi installed (`pip install pybotchi`)
- Pydantic installed (`pip install pydantic`)

## Learning Path

For the best learning experience, follow this order:

1. Start with `simple_state_example.py` to understand state management
2. Move to `routing_example.py` to learn routing patterns
3. Study `lifecycle_hooks_example.py` for comprehensive lifecycle understanding
4. Explore `nested_architecture_example.py` for hierarchical design
5. Complete with `concurrent_execution_example.py` for performance optimization

## Extending Examples

Feel free to modify and extend these examples to experiment with different patterns. Each example is designed to be a starting point for your own exploration.
