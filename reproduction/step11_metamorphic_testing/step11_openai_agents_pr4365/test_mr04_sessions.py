"""MR-04: Zero-history metamorphic relation, OpenAI Agents SDK PR #4365.

Execute this identical file against isolated historical buggy and fixed SDK installs.
No OpenAI API key or network is needed. Tests use mocked external API methods.
"""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from agents.memory.openai_conversations_session import OpenAIConversationsSession
from agents.memory.session_settings import SessionSettings


class AsyncItems:
    """Minimal async iterable emulating a Conversations API page."""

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
    client.conversations.create = AsyncMock(return_value=MagicMock(id="mr04-session-id"))
    # The mock returns one item even for limit 0, exposing incorrect forwarding.
    # The fixed implementation must not call this endpoint for a zero limit.
    item = MagicMock()
    item.model_dump.return_value = {"role": "user", "content": "existing-message"}
    client.conversations.items.list = MagicMock(return_value=AsyncItems([item]))
    return client


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", [
    "explicit_zero",
    "settings_zero",
    "explicit_override_zero",
])
async def test_mr04_zero_history_boundary(mode):
    """Changing the effective history limit to 0 keeps no history and avoids API listing."""
    client = mock_client()
    if mode == "explicit_zero":
        session = OpenAIConversationsSession(openai_client=client)
        output = await session.get_items(limit=0)
    elif mode == "settings_zero":
        session = OpenAIConversationsSession(
            openai_client=client,
            session_settings=SessionSettings(limit=0),
        )
        output = await session.get_items()
    else:
        session = OpenAIConversationsSession(
            openai_client=client,
            session_settings=SessionSettings(limit=5),
        )
        output = await session.get_items(limit=0)

    assert session.session_id == "mr04-session-id", "Session was not initialized"
    client.conversations.create.assert_awaited_once_with(items=[])
    assert output == [], f"MR-04: expected no history for {mode}, got {output!r}"
    client.conversations.items.list.assert_not_called()


@pytest.mark.asyncio
async def test_positive_limit_control():
    """A valid positive limit should still call the API and retrieve one item."""
    client = mock_client()
    session = OpenAIConversationsSession(openai_client=client)
    output = await session.get_items(limit=1)
    assert len(output) == 1
    assert output[0]["content"] == "existing-message"
    assert session.session_id == "mr04-session-id"
    client.conversations.items.list.assert_called_once_with(
        conversation_id="mr04-session-id", limit=1, order="desc"
    )


def test_record_import_path():
    import agents.memory.openai_conversations_session as module

    print("MR04 LOADED", Path(module.__file__).resolve())
    assert "site-packages" in str(Path(module.__file__).resolve()).lower()
