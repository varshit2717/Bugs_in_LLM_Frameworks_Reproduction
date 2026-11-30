
"""
BL-02: Conventional Testing for AutoGen
Tool-Result Association.

Historical PR:
https://github.com/microsoft/autogen/pull/5509

Comparison experiment: MR-02

Oracle: Explicit expected outputs
Behavioral test cases: 3
Environment verification tests: 1
AssistantAgent.run invocations: 3
Planned tool executions: 9
External LLM required: No
"""

import json
import importlib
import inspect

import pytest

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


async def distinct_tool(input: str) -> str:
    """Return a unique deterministic tool result."""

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


# BL02-T1: Original request order

@pytest.mark.asyncio
async def test_bl02_t1_original_order():

    summary, execution = await execute_tool_requests(
        ("alpha", "beta", "gamma")
    )

    expected = [
        "result:alpha",
        "result:beta",
        "result:gamma",
    ]

    assert summary == expected
    assert execution == expected


# BL02-T2: First permutation

@pytest.mark.asyncio
async def test_bl02_t2_first_permutation():

    summary, execution = await execute_tool_requests(
        ("gamma", "alpha", "beta")
    )

    expected = [
        "result:gamma",
        "result:alpha",
        "result:beta",
    ]

    assert summary == expected
    assert execution == expected


# BL02-T3: Second permutation

@pytest.mark.asyncio
async def test_bl02_t3_second_permutation():

    summary, execution = await execute_tool_requests(
        ("beta", "gamma", "alpha")
    )

    expected = [
        "result:beta",
        "result:gamma",
        "result:alpha",
    ]

    assert summary == expected
    assert execution == expected


# BL02-T4: Environment verification

def test_bl02_t4_record_imported_modules():

    for module_name in [
        "autogen_agentchat.agents._assistant_agent",
        "autogen_core",
        "autogen_ext.models.replay",
    ]:

        module = importlib.import_module(
            module_name
        )

        print(
            f"BL02 LOADED {module_name} "
            f"from {inspect.getfile(module)}"
        )
