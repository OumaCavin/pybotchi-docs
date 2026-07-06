"""
Nested Architecture Example

This example demonstrates PyBotchi's support for nested agent architectures.
Nested agents enable complex hierarchical workflows where parent agents
coordinate child agents, which can in turn coordinate their own children.

Author: Cavin Otieno
"""

import asyncio
from pybotchi import Action, ActionReturn, Context
from pydantic import Field


class ComplexWorkflowAgent(Action):
    """
    A complex agent with multiple levels of nested sub-agents.
    This demonstrates how PyBotchi supports hierarchical agent design.
    """

    class DataIngestion(Action):
        """First stage: Ingest data from various sources."""

        class FetchFromDatabase(Action):
            async def pre(self, context):
                await context.add_response(self, {
                    "stage": "ingestion",
                    "source": "database",
                    "records": 100
                })
                return ActionReturn.GO

        class FetchFromAPI(Action):
            async def pre(self, context):
                await context.add_response(self, {
                    "stage": "ingestion",
                    "source": "api",
                    "records": 50
                })
                return ActionReturn.GO

        async def child_selection(self, context):
            return [self.FetchFromDatabase, self.FetchFromAPI]

    class DataTransformation(Action):
        """Second stage: Transform and clean data."""

        class CleanData(Action):
            async def pre(self, context):
                previous_data = self.get_previous_stage_data(context, "database")
                cleaned = len(previous_data) * 0.95
                await context.add_response(self, {
                    "stage": "transformation",
                    "task": "clean",
                    "records_processed": int(cleaned)
                })
                return ActionReturn.GO

        class NormalizeData(Action):
            async def pre(self, context):
                previous_data = self.get_previous_stage_data(context, "api")
                normalized = len(previous_data) * 0.90
                await context.add_response(self, {
                    "stage": "transformation",
                    "task": "normalize",
                    "records_processed": int(normalized)
                })
                return ActionReturn.GO

        async def child_selection(self, context):
            return [self.CleanData, self.NormalizeData]

        def get_previous_stage_data(self, context, source):
            results = []
            for prompt in context.prompts:
                if prompt.get("role") == "assistant":
                    content = prompt.get("content", {})
                    if isinstance(content, dict) and content.get("source") == source:
                        results.append(content)
            return results

    class DataAnalysis(Action):
        """Third stage: Analyze processed data."""

        class StatisticalAnalysis(Action):
            async def pre(self, context):
                await context.add_response(self, {
                    "stage": "analysis",
                    "type": "statistical",
                    "metrics": ["mean", "median", "mode"]
                })
                return ActionReturn.GO

        class TrendAnalysis(Action):
            async def pre(self, context):
                await context.add_response(self, {
                    "stage": "analysis",
                    "type": "trend",
                    "trends": ["increasing", "stable", "decreasing"]
                })
                return ActionReturn.GO

        async def child_selection(self, context):
            return [self.StatisticalAnalysis, self.TrendAnalysis]

    class Reporting(Action):
        """Fourth stage: Generate reports from analysis."""

        class GenerateSummary(Action):
            async def pre(self, context):
                analysis_results = self.collect_analysis_results(context)
                await context.add_response(self, {
                    "stage": "reporting",
                    "report_type": "summary",
                    "sections": len(analysis_results)
                })
                return ActionReturn.GO

        class GenerateDetailedReport(Action):
            async def pre(self, context):
                await context.add_response(self, {
                    "stage": "reporting",
                    "report_type": "detailed",
                    "pages": 15
                })
                return ActionReturn.GO

        async def child_selection(self, context):
            return [self.GenerateSummary, self.GenerateDetailedReport]

    async def child_selection(self, context):
        return [
            self.DataIngestion,
            self.DataTransformation,
            self.DataAnalysis,
            self.Reporting
        ]

    async def post(self, context):
        all_results = self.summarize_results(context)
        await context.add_response(self, {
            "workflow": "completed",
            "summary": all_results
        })
        return ActionReturn.GO

    def summarize_results(self, context):
        stages = {}
        for prompt in context.prompts:
            if prompt.get("role") == "assistant":
                content = prompt.get("content", {})
                if isinstance(content, dict) and "stage" in content:
                    stage = content["stage"]
                    if stage not in stages:
                        stages[stage] = []
                    stages[stage].append(content)
        return stages


async def demonstrate_nested_architecture():
    """Demonstrate the nested agent architecture."""

    print("Complex Nested Workflow Execution")
    print("=" * 60)

    context = Context(
        prompts=[
            {
                "role": "system",
                "content": """You are orchestrating a complex data workflow.
                The workflow has four main stages: ingestion, transformation,
                analysis, and reporting. Each stage may have multiple parallel tasks."""
            },
            {
                "role": "user",
                "content": "Execute the complete data workflow pipeline."
            }
        ]
    )

    await context.start(ComplexWorkflowAgent)

    print("\nWorkflow Execution Results:")
    print("-" * 60)

    for prompt in context.prompts:
        if prompt.get("role") == "assistant":
            content = prompt.get("content", {})
            if isinstance(content, dict):
                stage = content.get("stage", content.get("workflow", "unknown"))
                print(f"  [{stage}] {content}")

    print("\n" + "=" * 60)
    print("Workflow completed successfully!")


class SimpleNestedExample(Action):
    """
    A simpler nested example showing basic parent-child relationships.
    """

    class FirstLevelChild(Action):
        class SecondLevelChild(Action):
            async def pre(self, context):
                await context.add_response(self, {
                    "level": 2,
                    "message": "Second level execution"
                })
                return ActionReturn.GO

        async def child_selection(self, context):
            return [self.SecondLevelChild]

        async def pre(self, context):
            await context.add_response(self, {
                "level": 1,
                "message": "First level execution"
            })
            return ActionReturn.GO


async def demonstrate_simple_nesting():
    """Demonstrate simple nested structure."""

    print("\nSimple Nested Structure")
    print("=" * 60)

    context = Context(
        prompts=[
            {"role": "system", "content": "Execute nested actions."},
            {"role": "user", "content": "Run the nested workflow."}
        ]
    )

    await context.start(SimpleNestedExample)

    for prompt in context.prompts:
        if prompt.get("role") == "assistant":
            content = prompt.get("content", {})
            if isinstance(content, dict):
                level = content.get("level", "?")
                print(f"  Level {level}: {content.get('message', content)}")


if __name__ == "__main__":
    asyncio.run(demonstrate_nested_architecture())
    asyncio.run(demonstrate_simple_nesting())
