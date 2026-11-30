"""MR-02 for Microsoft AutoGen PR #5509 (historical versions, offline replay).

Real framework integration test: runs the historical AssistantAgent with a replay
model client (no external LLM API). This test has NOT been executed on either
historical revision by this distribution's author. Run using README instructions.
"""
import json
import importlib
import inspect
import pytest
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.messages import ToolCallSummaryMessage, ToolCallExecutionEvent
from autogen_core import FunctionCall
from autogen_core.models import CreateResult, RequestUsage
from autogen_ext.models.replay import ReplayChatCompletionClient


async def distinct_tool(input: str) -> str:
    """Return a unique value for every distinct independent input."""
    return f"result:{input}"


@pytest.mark.asyncio
@pytest.mark.parametrize('order', [
    ('alpha', 'beta', 'gamma'),
    ('gamma', 'alpha', 'beta'),
    ('beta', 'gamma', 'alpha'),
])
async def test_empty_ids_preserve_result_association_after_permutation(order):
    # Controlled LLM output: distinct requests, identical empty call IDs.
    calls = [
        FunctionCall(id='', name='distinct_tool', arguments=json.dumps({'input': item}))
        for item in order
    ]
    client = ReplayChatCompletionClient([
        CreateResult(
            content=calls,
            finish_reason='function_calls',
            usage=RequestUsage(prompt_tokens=1, completion_tokens=1),
            cached=False,
        )
    ])
    client._model_info['function_calling'] = True  # historical replay client property
    agent = AssistantAgent('mr02_assistant', model_client=client, tools=[distinct_tool])
    run = await agent.run(task='execute all independent tool requests')
    summaries = [m for m in run.messages if isinstance(m, ToolCallSummaryMessage)]
    execution = [m for m in run.messages if isinstance(m, ToolCallExecutionEvent)]
    assert len(summaries) == 1, 'Expected one summary message'
    assert len(execution) == 1, 'Expected one tool execution event'

    actual = summaries[0].content.splitlines()
    expected = [f'result:{item}' for item in order]
    assert actual == expected, (
        f'MR-02 violated: request order {order}; actual summary {actual}; '
        f'expected correctly matched results {expected}'
    )
    # The actual tool execution event should itself contain all 3 unique results.
    # The historical regression concerns subsequent call-to-result correlation.
    assert [r.content for r in execution[0].content] == expected


def test_record_imported_autogen_modules():
    for module_name in ['autogen_agentchat.agents._assistant_agent',
                        'autogen_core', 'autogen_ext.models.replay']:
        module = importlib.import_module(module_name)
        print(f'MR02 LOADED {module_name} from {inspect.getfile(module)}')
