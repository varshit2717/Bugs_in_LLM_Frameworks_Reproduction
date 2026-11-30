
"""
BL-03: Conventional Testing for AutoGen
Model Context Configuration Restoration.

Historical PR:
https://github.com/microsoft/autogen/pull/6337

Comparison experiment: MR-03

Oracle: Explicit expected context type and buffer size

Behavioral tests: 4
Environment verification tests: 1
Agent serialization/deserialization round-trips: 4
External LLM required: No
"""

import inspect

from autogen_agentchat.agents import AssistantAgent

from autogen_core.model_context import (
    BufferedChatCompletionContext,
    UnboundedChatCompletionContext,
)

from autogen_ext.models.replay import (
    ReplayChatCompletionClient,
)


def restore_buffered_agent(buffer_size):

    source_context = BufferedChatCompletionContext(
        buffer_size=buffer_size
    )

    agent = AssistantAgent(
        name="mr03_agent",
        model_client=ReplayChatCompletionClient([]),
        model_context=source_context,
    )

    serialized_agent = agent.dump_component()

    # Precondition: the serialized agent must
    # contain the supplied context configuration.

    assert "model_context" in serialized_agent.config

    assert serialized_agent.config[
        "model_context"
    ] == source_context.dump_component().model_dump()

    restored_agent = AssistantAgent.load_component(
        serialized_agent
    )

    return restored_agent.model_context


# BL03-T1: Buffer size 2

def test_bl03_t1_buffer_size_2():

    restored_context = restore_buffered_agent(2)

    assert isinstance(
        restored_context,
        BufferedChatCompletionContext,
    )

    config = restored_context.dump_component()

    assert config.config["buffer_size"] == 2


# BL03-T2: Buffer size 5

def test_bl03_t2_buffer_size_5():

    restored_context = restore_buffered_agent(5)

    assert isinstance(
        restored_context,
        BufferedChatCompletionContext,
    )

    config = restored_context.dump_component()

    assert config.config["buffer_size"] == 5


# BL03-T3: Buffer size 8

def test_bl03_t3_buffer_size_8():

    restored_context = restore_buffered_agent(8)

    assert isinstance(
        restored_context,
        BufferedChatCompletionContext,
    )

    config = restored_context.dump_component()

    assert config.config["buffer_size"] == 8


# BL03-T4: Default context control

def test_bl03_t4_default_context():

    agent = AssistantAgent(
        name="mr03_default",
        model_client=ReplayChatCompletionClient([]),
    )

    restored_agent = AssistantAgent.load_component(
        agent.dump_component()
    )

    assert isinstance(
        restored_agent.model_context,
        UnboundedChatCompletionContext,
    )


# BL03-T5: Environment verification

def test_bl03_t5_record_loaded_modules():

    import autogen_agentchat.agents._assistant_agent \
        as assistant_module

    import autogen_core
    import autogen_ext.models.replay as replay_module

    print(
        "BL03 AutoGen agent source:",
        inspect.getfile(assistant_module),
    )

    print(
        "BL03 AutoGen core source:",
        inspect.getfile(autogen_core),
    )

    print(
        "BL03 AutoGen replay source:",
        inspect.getfile(replay_module),
    )

    assert "autogen_agentchat" in inspect.getfile(
        assistant_module
    )
