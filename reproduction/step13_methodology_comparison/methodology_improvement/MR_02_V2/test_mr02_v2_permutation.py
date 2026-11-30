
"""
MR-02-V2: Improved Metamorphic Testing
for AutoGen Tool-Result Association.

Historical PR:
https://github.com/microsoft/autogen/pull/5509

Relation: Permutation equivariance
Improvement: Shared source execution

Metamorphic relations: 2
Agent execution budget: 3
Planned tool executions: 9
External LLM required: No
"""

import json
import pytest
import pytest_asyncio

from autogen_agentchat.agents import AssistantAgent

from autogen_agentchat.messages import (
    ToolCallSummaryMessage,
    ToolCallExecutionEvent,
)

from autogen_core import FunctionCall

from autogen_core.models import (
    CreateResult,
    RequestUsage,
)

from autogen_ext.models.replay import (
    ReplayChatCompletionClient,
)


SOURCE_ORDER = ("alpha", "beta", "gamma")


async def distinct_tool(input: str) -> str:

    return f"result:{input}"


async def execute_tool_requests(order):

    calls = [
        FunctionCall(
            id="",
            name="distinct_tool",
            arguments=json.dumps({
                "input": item
            }),
        )
        for item in order
    ]

    client = ReplayChatCompletionClient([
        CreateResult(
            content=calls,
            finish_reason="function_calls",
            usage=RequestUsage(
                prompt_tokens=1,
                completion_tokens=1,
            ),
            cached=False,
        )
    ])

    client._model_info["function_calling"] = True

    agent = AssistantAgent(
        "mr02_assistant",
        model_client=client,
        tools=[distinct_tool],
    )

    run = await agent.run(
        task="execute all independent tool requests"
    )

    summaries = [
        message
        for message in run.messages
        if isinstance(
            message, ToolCallSummaryMessage
        )
    ]

    execution = [
        message
        for message in run.messages
        if isinstance(
            message, ToolCallExecutionEvent
        )
    ]

    assert len(summaries) == 1
    assert len(execution) == 1

    summary_results = (
        summaries[0].content.splitlines()
    )

    execution_results = [
        result.content
        for result in execution[0].content
    ]

    return summary_results, execution_results


# Shared source execution.

@pytest_asyncio.fixture(
    scope="session",
    loop_scope="session",
)
async def source_results():

    return await execute_tool_requests(
        SOURCE_ORDER
    )


def permute(values, permutation):

    return [
        values[index]
        for index in permutation
    ]


async def verify_permutation(
    source_results,
    permutation,
):

    source_summary, source_execution = (
        source_results
    )

    followup_order = tuple(
        permute(SOURCE_ORDER, permutation)
    )

    followup_summary, followup_execution = (
        await execute_tool_requests(
            followup_order
        )
    )

    # Validate underlying tool execution.
    assert len(source_execution) == 3
    assert len(set(source_execution)) == 3

    assert source_execution == [
        f"result:{item}"
        for item in SOURCE_ORDER
    ]

    # MR-1: Summary permutation equivariance.
    assert followup_summary == permute(
        source_summary,
        permutation,
    ), (
        "BUG: summary permutation relation violated"
    )

    # MR-2: Execution permutation equivariance.
    assert followup_execution == permute(
        source_execution,
        permutation,
    )

    # Cross-component consistency checks.
    assert source_summary == source_execution
    assert followup_summary == followup_execution


# MR02-V2-R1: First permutation.

@pytest.mark.asyncio
async def test_mr02_v2_r1_first_permutation(
    source_results,
):

    await verify_permutation(
        source_results,
        (2, 0, 1),
    )


# MR02-V2-R2: Second permutation.

@pytest.mark.asyncio
async def test_mr02_v2_r2_second_permutation(
    source_results,
):

    await verify_permutation(
        source_results,
        (1, 2, 0),
    )
