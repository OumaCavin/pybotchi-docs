"""
Concurrent Execution Example

This example demonstrates PyBotchi's support for concurrent agent execution.
The __concurrent__ attribute enables parallel execution of child agents,
maximizing throughput for independent tasks.

Author: Cavin Otieno
"""

import asyncio
import time
from pybotchi import Action, ActionReturn, Context
from pydantic import Field


class SequentialExecutionAgent(Action):
    """
    An agent that executes children sequentially (default behavior).
    Each child waits for the previous one to complete.
    """

    class Task1(Action):
        async def pre(self, context):
            await asyncio.sleep(0.1)
            await context.add_response(self, {"task": 1, "time": time.time()})
            return ActionReturn.GO

    class Task2(Action):
        async def pre(self, context):
            await asyncio.sleep(0.1)
            await context.add_response(self, {"task": 2, "time": time.time()})
            return ActionReturn.GO

    class Task3(Action):
        async def pre(self, context):
            await asyncio.sleep(0.1)
            await context.add_response(self, {"task": 3, "time": time.time()})
            return ActionReturn.GO

    async def child_selection(self, context):
        return [self.Task1, self.Task2, self.Task3]


class ConcurrentExecutionAgent(Action):
    """
    An agent that executes children concurrently.
    All children run in parallel, significantly reducing total execution time.
    """

    __concurrent__ = True

    class Task1(Action):
        async def pre(self, context):
            await asyncio.sleep(0.1)
            await context.add_response(self, {"task": 1, "time": time.time()})
            return ActionReturn.GO

    class Task2(Action):
        async def pre(self, context):
            await asyncio.sleep(0.1)
            await context.add_response(self, {"task": 2, "time": time.time()})
            return ActionReturn.GO

    class Task3(Action):
        async def pre(self, context):
            await asyncio.sleep(0.1)
            await context.add_response(self, {"task": 3, "time": time.time()})
            return ActionReturn.GO

    async def child_selection(self, context):
        return [self.Task1, self.Task2, self.Task3]


class DataPipelineAgent(Action):
    """
    A realistic example: data processing pipeline with concurrent stages.
    """

    class FetchData(Action):
        source: str = Field(description="Data source identifier")

        async def pre(self, context):
            await asyncio.sleep(0.1)
            await context.add_response(self, {
                "stage": "fetch",
                "source": self.source,
                "records": 100
            })
            return ActionReturn.GO

    class ProcessData(Action):
        async def pre(self, context):
            await asyncio.sleep(0.15)
            await context.add_response(self, {
                "stage": "process",
                "records_processed": 100
            })
            return ActionReturn.GO

    class ValidateData(Action):
        async def pre(self, context):
            await asyncio.sleep(0.1)
            await context.add_response(self, {
                "stage": "validate",
                "valid_records": 95
            })
            return ActionReturn.GO

    class TransformData(Action):
        async def pre(self, context):
            await asyncio.sleep(0.12)
            await context.add_response(self, {
                "stage": "transform",
                "transformed_records": 95
            })
            return ActionReturn.GO

    class SaveData(Action):
        async def pre(self, context):
            await asyncio.sleep(0.08)
            await context.add_response(self, {
                "stage": "save",
                "records_saved": 95
            })
            return ActionReturn.GO

    __concurrent__ = True

    async def child_selection(self, context):
        return [
            self.FetchData(source="database"),
            self.ProcessData(),
            self.ValidateData(),
            self.TransformData(),
            self.SaveData()
        ]

    async def post(self, context):
        all_results = self.collect_results(context)
        await context.add_response(self, {
            "pipeline": "completed",
            "total_stages": len(all_results),
            "results": all_results
        })
        return ActionReturn.GO

    def collect_results(self, context):
        results = []
        for prompt in context.prompts:
            if prompt.get("role") == "assistant":
                content = prompt.get("content", {})
                if isinstance(content, dict) and "stage" in content:
                    results.append(content)
        return results


async def compare_execution_times():
    """Compare sequential vs concurrent execution times."""

    print("Execution Time Comparison")
    print("=" * 60)

    print("\n1. Sequential Execution:")
    start = time.time()
    context1 = Context(
        prompts=[
            {"role": "system", "content": "Execute tasks sequentially."},
            {"role": "user", "content": "Run sequential tasks"}
        ]
    )
    await context1.start(SequentialExecutionAgent)
    sequential_time = time.time() - start
    print(f"   Total time: {sequential_time:.3f} seconds")
    print(f"   Expected: ~0.3 seconds (3 tasks × 0.1s each)")

    print("\n2. Concurrent Execution:")
    start = time.time()
    context2 = Context(
        prompts=[
            {"role": "system", "content": "Execute tasks concurrently."},
            {"role": "user", "content": "Run concurrent tasks"}
        ]
    )
    await context2.start(ConcurrentExecutionAgent)
    concurrent_time = time.time() - start
    print(f"   Total time: {concurrent_time:.3f} seconds")
    print(f"   Expected: ~0.1 seconds (parallel execution)")

    speedup = sequential_time / concurrent_time if concurrent_time > 0 else 0
    print(f"\n   Speedup: {speedup:.2f}x faster with concurrency")

    print("\n3. Data Pipeline (Concurrent):")
    start = time.time()
    context3 = Context(
        prompts=[
            {"role": "system", "content": "Execute data pipeline."},
            {"role": "user", "content": "Process data pipeline"}
        ]
    )
    await context3.start(DataPipelineAgent)
    pipeline_time = time.time() - start
    print(f"   Total time: {pipeline_time:.3f} seconds")
    print(f"   Expected: ~0.15 seconds (longest single task)")

    print("\n" + "=" * 60)
    print("Conclusion: Concurrent execution significantly reduces total time")
    print("           when tasks are independent and can run in parallel.")


async def demonstrate_concurrent_pipeline():
    """Demonstrate the concurrent data pipeline."""

    print("\n" + "=" * 60)
    print("Concurrent Data Pipeline Demonstration")
    print("=" * 60)

    context = Context(
        prompts=[
            {"role": "system", "content": "Execute data processing pipeline."},
            {"role": "user", "content": "Process customer data"}
        ]
    )

    await context.start(DataPipelineAgent)

    print("\nPipeline Results:")
    for prompt in context.prompts:
        if prompt.get("role") == "assistant":
            content = prompt.get("content", {})
            if isinstance(content, dict):
                if "stage" in content:
                    print(f"  [{content['stage']}] {content}")
                elif "pipeline" in content:
                    print(f"\n  [complete] {content}")


if __name__ == "__main__":
    asyncio.run(compare_execution_times())
    asyncio.run(demonstrate_concurrent_pipeline())
