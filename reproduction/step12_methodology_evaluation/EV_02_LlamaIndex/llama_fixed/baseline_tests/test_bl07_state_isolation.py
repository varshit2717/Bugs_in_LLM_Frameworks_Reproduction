
"""
BL-07: Conventional Testing for LlamaIndex State Isolation.

Historical PR:
https://github.com/run-llama/llama_index/pull/21780

Comparison experiment: EV-02

Oracle: Explicit expected state
Test cases: 4
State initialization budget: 5
External LLM required: No
"""

from types import SimpleNamespace

import pytest

from llama_index.core.agent.workflow import AgentWorkflow
from llama_index.core.agent.workflow.base_agent import BaseWorkflowAgent
from llama_index.core.workflow import StartEvent


class FakeStore:
    """Minimal asynchronous context store."""

    def __init__(self):
        self.values = {}

    async def get(self, key, default=None):
        return self.values.get(key, default)

    async def set(self, key, value):
        self.values[key] = value


def make_context():
    return SimpleNamespace(store=FakeStore())


def make_event():
    return StartEvent(memory="ev02-test-memory")


async def init_multi_agent(initial_state):

    workflow = SimpleNamespace(
        initial_state=initial_state,
        root_agent="test_agent",
        agents={
            "test_agent": SimpleNamespace(
                can_handoff_to=None,
                llm=None,
            )
        },
        handoff_output_prompt=SimpleNamespace(
            get_template=lambda: "handoff"
        ),
        early_stopping_method="force",
    )

    ctx = make_context()

    await AgentWorkflow._init_context(
        workflow, ctx, make_event()
    )

    return ctx


async def init_single_agent(initial_state):

    agent = SimpleNamespace(
        initial_state=initial_state,
        llm=None,
        early_stopping_method="force",
    )

    ctx = make_context()

    await BaseWorkflowAgent._init_context(
        agent, ctx, make_event()
    )

    return ctx


# BL07-T1: Multi-agent state isolation

@pytest.mark.asyncio
async def test_bl07_t1_multi_agent_state():

    original = {
        "counter": 0,
        "history": [],
    }

    first = await init_multi_agent(original)
    first_state = await first.store.get("state")

    first_state["counter"] = 10
    first_state["history"].append("run-1")

    second = await init_multi_agent(original)
    second_state = await second.store.get("state")

    expected = {
        "counter": 0,
        "history": [],
    }

    assert original == expected
    assert second_state == expected


# BL07-T2: Nested dictionary isolation

@pytest.mark.asyncio
async def test_bl07_t2_nested_dictionary():

    original = {
        "settings": {
            "temperature": 0.5,
            "mode": "default",
        }
    }

    ctx = await init_single_agent(original)
    state = await ctx.store.get("state")

    state["settings"]["temperature"] = 0.9

    expected = {
        "settings": {
            "temperature": 0.5,
            "mode": "default",
        }
    }

    assert original == expected


# BL07-T3: Nested list isolation

@pytest.mark.asyncio
async def test_bl07_t3_nested_list():

    original = {
        "messages": ["initial"],
        "metadata": {
            "tags": ["baseline"],
        },
    }

    ctx = await init_single_agent(original)
    state = await ctx.store.get("state")

    state["messages"].append("new-message")
    state["metadata"]["tags"].append("modified")

    expected = {
        "messages": ["initial"],
        "metadata": {
            "tags": ["baseline"],
        },
    }

    assert original == expected


# BL07-T4: Scalar-state control

@pytest.mark.asyncio
async def test_bl07_t4_scalar_control():

    original = {
        "counter": 0,
        "status": "ready",
    }

    ctx = await init_single_agent(original)
    state = await ctx.store.get("state")

    expected = {
        "counter": 0,
        "status": "ready",
    }

    assert state == expected

    state["counter"] = 1

    assert original == expected
