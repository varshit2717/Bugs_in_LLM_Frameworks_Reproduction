"""MR-03: Agent model_context configuration survives serialization/deserialization.

Uses the actual AutoGen AssistantAgent/BufferedChatCompletionContext implementation.
Run under two independent historical installations from PR #6337.
No paid API or real model request required.
"""
import inspect
import pytest

from autogen_agentchat.agents import AssistantAgent
from autogen_core.model_context import BufferedChatCompletionContext
from autogen_ext.models.replay import ReplayChatCompletionClient


@pytest.mark.parametrize('buffer_size', [2, 5, 8])
def test_mr03_context_configuration_preserved(buffer_size):
    """MR: modifying buffer_size must be preserved after a config round-trip."""
    source_context = BufferedChatCompletionContext(buffer_size=buffer_size)
    agent = AssistantAgent(
        name='mr03_agent',
        model_client=ReplayChatCompletionClient([]),
        model_context=source_context,
    )
    original_context_config = agent.model_context.dump_component()
    serialized_agent = agent.dump_component()
    # Check the input actually contains the varied configuration.
    assert serialized_agent.config['model_context'] == original_context_config.model_dump(), (
        'Precondition failed: model context was not present in serialized configuration'
    )
    restored_agent = AssistantAgent.load_component(serialized_agent)
    restored_context_config = restored_agent.model_context.dump_component()
    assert restored_context_config == original_context_config, (
        f'MR-03 violated with buffer_size={buffer_size}: '
        f'original={original_context_config}; restored={restored_context_config}'
    )


def test_mr03_default_context_control():
    """Control: default model context should still deserialize normally."""
    agent = AssistantAgent(name='mr03_default', model_client=ReplayChatCompletionClient([]))
    restored = AssistantAgent.load_component(agent.dump_component())
    assert restored.model_context.dump_component() == agent.model_context.dump_component()


def test_report_loaded_modules():
    import autogen_agentchat.agents._assistant_agent as assistant_module
    import autogen_core
    import autogen_ext.models.replay as replay_module
    print('MR03 AutoGen agent source:', inspect.getfile(assistant_module))
    print('MR03 AutoGen core source:', inspect.getfile(autogen_core))
    print('MR03 AutoGen replay source:', inspect.getfile(replay_module))
    assert 'autogen_agentchat' in inspect.getfile(assistant_module)
