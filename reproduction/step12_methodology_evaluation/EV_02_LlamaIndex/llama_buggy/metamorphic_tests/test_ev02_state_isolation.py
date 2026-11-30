
"""
EV-02: LlamaIndex Workflow Initial-State Isolation

PR: https://github.com/run-llama/llama_index/pull/21780

T1: Multi-agent state isolation
T2: Single-agent nested dictionary isolation
T3: Single-agent nested list isolation
T4: Immutable/scalar state control

Uses real LlamaIndex initialization methods with lightweight
context doubles. No network calls or API keys required.
"""

from copy import deepcopy
from types import SimpleNamespace

import pytest

from llama_index.core.agent.workflow import AgentWorkflow
from llama_index.core.agent.workflow.base_agent import BaseWorkflowAgent
from llama_index.core.workflow import StartEvent


class FakeStore:
    """Minimal async store used to isolate state initialization."""

    def __init__(self):
        self.values = {}

    async def get(self, key, default=None):
        return self.values.get(key, default)

    async def set(self, key, value):
        self.values[key] = value


def make_context():
    return SimpleNamespace(store=FakeStore())


def make_event():
    # Truthy memory prevents creation of an actual LLM-backed memory.
    return StartEvent(memory="ev02-test-memory")


async def init_multi_agent(initial_state):
    """Run the real multi-agent initialization method."""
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
    """Run the real single-agent initialization method."""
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


# EV02-T1: Multi-agent state isolation

@pytest.mark.asyncio
async def test_ev02_t1_multi_agent_state_isolation():
    original = {
        "counter": 0,
        "history": [],
    }
    snapshot = deepcopy(original)

    first = await init_multi_agent(original)
    first_state = await first.store.get("state")

    first_state["counter"] = 10
    first_state["history"].append("run-1")

    second = await init_multi_agent(original)
    second_state = await second.store.get("state")

    assert original == snapshot, (
        "BUG: workflow initial state was mutated"
    )
    assert second_state == snapshot, (
        "BUG: previous execution leaked into new context"
    )


# EV02-T2: Nested dictionary isolation

@pytest.mark.asyncio
async def test_ev02_t2_nested_dictionary_isolation():
    original = {
        "settings": {
            "temperature": 0.5,
            "mode": "default",
        }
    }
    snapshot = deepcopy(original)

    ctx = await init_single_agent(original)
    state = await ctx.store.get("state")

    state["settings"]["temperature"] = 0.9

    assert original == snapshot, (
        "BUG: nested dictionary mutation escaped the context"
    )


# EV02-T3: Nested list isolation

@pytest.mark.asyncio
async def test_ev02_t3_nested_list_isolation():
    original = {
        "messages": ["initial"],
        "metadata": {
            "tags": ["baseline"]
        },
    }
    snapshot = deepcopy(original)

    ctx = await init_single_agent(original)
    state = await ctx.store.get("state")

    state["messages"].append("new-message")
    state["metadata"]["tags"].append("modified")

    assert original == snapshot, (
        "BUG: nested list mutation escaped the context"
    )


# EV02-T4: Scalar-state control

@pytest.mark.asyncio
async def test_ev02_t4_scalar_state_control():
    original = {
        "counter": 0,
        "status": "ready",
    }
    snapshot = deepcopy(original)

    ctx = await init_single_agent(original)
    state = await ctx.store.get("state")

    assert state == snapshot

    state["counter"] = 1

    # Top-level updates should not modify the original.
    assert original == snapshot
