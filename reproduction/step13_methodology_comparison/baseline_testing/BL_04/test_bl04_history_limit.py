
"""
BL-04: Conventional Testing for
OpenAI Agents SDK History Limit.

Historical PR:
https://github.com/openai/openai-agents-python/pull/4365

Comparison experiment: MR-04

Oracle: Explicit expected history and API behavior
Behavioral tests: 4
Environment verification tests: 1
Target get_items invocations: 4
External API calls: 0
"""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.memory.openai_conversations_session import (
    OpenAIConversationsSession,
)

from agents.memory.session_settings import (
    SessionSettings,
)


class AsyncItems:
    """Simulate an asynchronous Conversations API page."""

    def __init__(self, items):
        self.items = items

    def __aiter__(self):
        self._iterator = iter(self.items)
        return self

    async def __anext__(self):
        try:
            return next(self._iterator)
        except StopIteration:
            raise StopAsyncIteration


def mock_client():

    client = MagicMock()

    client.conversations.create = AsyncMock(
        return_value=MagicMock(
            id="mr04-session-id"
        )
    )

    item = MagicMock()

    item.model_dump.return_value = {
        "role": "user",
        "content": "existing-message",
    }

    client.conversations.items.list = MagicMock(
        return_value=AsyncItems([item])
    )

    return client


# BL04-T1: Explicit zero history limit.

@pytest.mark.asyncio
async def test_bl04_t1_explicit_zero():

    client = mock_client()

    session = OpenAIConversationsSession(
        openai_client=client,
    )

    output = await session.get_items(limit=0)

    assert session.session_id == "mr04-session-id"

    client.conversations.create.assert_awaited_once_with(
        items=[]
    )

    assert output == []

    client.conversations.items.list.assert_not_called()


# BL04-T2: Zero limit from session settings.

@pytest.mark.asyncio
async def test_bl04_t2_settings_zero():

    client = mock_client()

    session = OpenAIConversationsSession(
        openai_client=client,
        session_settings=SessionSettings(limit=0),
    )

    output = await session.get_items()

    assert session.session_id == "mr04-session-id"

    client.conversations.create.assert_awaited_once_with(
        items=[]
    )

    assert output == []

    client.conversations.items.list.assert_not_called()


# BL04-T3: Explicit zero overrides settings.

@pytest.mark.asyncio
async def test_bl04_t3_override_zero():

    client = mock_client()

    session = OpenAIConversationsSession(
        openai_client=client,
        session_settings=SessionSettings(limit=5),
    )

    output = await session.get_items(limit=0)

    assert session.session_id == "mr04-session-id"

    client.conversations.create.assert_awaited_once_with(
        items=[]
    )

    assert output == []

    client.conversations.items.list.assert_not_called()


# BL04-T4: Positive history limit control.

@pytest.mark.asyncio
async def test_bl04_t4_positive_limit():

    client = mock_client()

    session = OpenAIConversationsSession(
        openai_client=client,
    )

    output = await session.get_items(limit=1)

    assert len(output) == 1

    assert output[0]["content"] == "existing-message"

    assert session.session_id == "mr04-session-id"

    client.conversations.items.list.assert_called_once_with(
        conversation_id="mr04-session-id",
        limit=1,
        order="desc",
    )


# BL04-T5: Environment verification.

def test_bl04_t5_record_import_path():

    import agents.memory.openai_conversations_session as module

    path = Path(module.__file__).resolve()

    print("BL04 LOADED", path)

    assert "site-packages" in str(path).lower()
