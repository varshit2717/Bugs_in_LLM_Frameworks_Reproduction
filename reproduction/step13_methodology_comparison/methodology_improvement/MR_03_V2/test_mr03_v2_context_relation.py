
"""
MR-03-V2: Improved Metamorphic Testing
for AutoGen Context Configuration Restoration.

Historical PR:
https://github.com/microsoft/autogen/pull/6337

Relation: Configuration transformation consistency
Improvement: Shared source execution

Metamorphic tests: 2
Behavioral control tests: 1
Agent round-trip budget: 4
External LLM required: No
"""

import pytest

from autogen_agentchat.agents import AssistantAgent

from autogen_core.model_context import (
    BufferedChatCompletionContext,
    UnboundedChatCompletionContext,
)

from autogen_ext.models.replay import (
    ReplayChatCompletionClient,
)


SOURCE_BUFFER_SIZE = 2


def restore_context(buffer_size):

    source_context = BufferedChatCompletionContext(
        buffer_size=buffer_size
    )

    agent = AssistantAgent(
        name="mr03_agent",
        model_client=ReplayChatCompletionClient([]),
        model_context=source_context,
    )

    original_config = (
        source_context.dump_component()
    )

    serialized_agent = agent.dump_component()

    # Input serialization precondition.
    assert serialized_agent.config[
        "model_context"
    ] == original_config.model_dump()

    restored_agent = AssistantAgent.load_component(
        serialized_agent
    )

    restored_context = restored_agent.model_context

    return (
        original_config,
        restored_context.dump_component(),
        type(restored_context),
    )


# Shared source execution.
# Execute the source round-trip once.

@pytest.fixture(scope="session")
def source_result():

    return restore_context(
        SOURCE_BUFFER_SIZE
    )


def verify_transformation(
    source_result,
    delta,
):

    (
        source_original,
        source_restored,
        source_type,
    ) = source_result

    followup_size = (
        SOURCE_BUFFER_SIZE + delta
    )

    (
        followup_original,
        followup_restored,
        followup_type,
    ) = restore_context(
        followup_size
    )

    # Source validity checks.
    # Prevent vacuous equality when both
    # contexts are incorrectly discarded.

    assert source_type is (
        BufferedChatCompletionContext
    ), (
        "BUG: source context type was not preserved"
    )

    assert followup_type is (
        BufferedChatCompletionContext
    ), (
        "BUG: follow-up context type was not preserved"
    )

    # MR: Preserve provider identity.

    assert (
        followup_restored.provider
        == source_restored.provider
    )

    source_buffer = (
        source_restored.config["buffer_size"]
    )

    followup_buffer = (
        followup_restored.config["buffer_size"]
    )

    # MR: Preserve the transformation difference.

    assert (
        followup_buffer - source_buffer == delta
    ), (
        "BUG: buffer-size transformation "
        "was not preserved after restoration"
    )

    # Original round-trip preservation checks.

    assert source_restored == source_original

    assert followup_restored == followup_original


# MR03-V2-R1: Buffer size 2 -> 5.

def test_mr03_v2_r1_buffer_increment_3(
    source_result,
):

    verify_transformation(
        source_result,
        delta=3,
    )


# MR03-V2-R2: Buffer size 2 -> 8.

def test_mr03_v2_r2_buffer_increment_6(
    source_result,
):

    verify_transformation(
        source_result,
        delta=6,
    )


# MR03-V2-C1: Default context control.

def test_mr03_v2_default_context_control():

    agent = AssistantAgent(
        name="mr03_default",
        model_client=ReplayChatCompletionClient([]),
    )

    original_config = (
        agent.model_context.dump_component()
    )

    restored_agent = AssistantAgent.load_component(
        agent.dump_component()
    )

    assert isinstance(
        restored_agent.model_context,
        UnboundedChatCompletionContext,
    )

    assert (
        restored_agent.model_context.dump_component()
        == original_config
    )
