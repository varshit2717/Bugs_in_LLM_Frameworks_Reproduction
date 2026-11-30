
"""
MR-04-V2: Improved Metamorphic Testing
for OpenAI Agents SDK History Limit.

Historical PR:
https://github.com/openai/openai-agents-python/pull/4365

Relation: Boundary transformation consistency
Improvement: Shared source execution

Metamorphic test cases: 3
Target get_items invocation budget: 4
External API requests: 0
"""

from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio

from agents.memory.openai_conversations_session import (
    OpenAIConversationsSession,
)

from agents.memory.session_settings import (
    SessionSettings,
)


class AsyncItems:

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


async def observe_history(mode):

    client = mock_client()

    if mode == "positive":

        session = OpenAIConversationsSession(
            openai_client=client,
        )

        output = await session.get_items(limit=1)

    elif mode == "explicit_zero":

        session = OpenAIConversationsSession(
            openai_client=client,
        )

        output = await session.get_items(limit=0)

    elif mode == "settings_zero":

        session = OpenAIConversationsSession(
            openai_client=client,
            session_settings=SessionSettings(limit=0),
        )

        output = await session.get_items()

    elif mode == "override_zero":

        session = OpenAIConversationsSession(
            openai_client=client,
            session_settings=SessionSettings(limit=5),
        )

        output = await session.get_items(limit=0)

    else:

        raise ValueError(f"Unknown mode: {mode}")

    return {
        "history": output,
        "history_length": len(output),
        "list_count": (
            client.conversations.items.list.call_count
        ),
        "create_count": (
            client.conversations.create.await_count
        ),
        "session_id": session.session_id,
        "list_args": (
            client.conversations.items.list.call_args
        ),
        "create_args": (
            client.conversations.create.await_args
        ),
    }


# Shared source execution.

@pytest_asyncio.fixture(
    scope="session",
    loop_scope="session",
)
async def source_result():

    return await observe_history("positive")


async def verify_zero_transformation(
    source_result,
    mode,
):

    followup = await observe_history(mode)

    # Source validity checks.

    assert source_result["history_length"] == 1

    assert source_result["history"][0][
        "content"
    ] == "existing-message"

    assert source_result["list_count"] == 1

    assert source_result["create_count"] == 1

    assert source_result["session_id"] == (
        "mr04-session-id"
    )

    assert source_result["list_args"].kwargs == {
        "conversation_id": "mr04-session-id",
        "limit": 1,
        "order": "desc",
    }

    # MR-1: History reduction under
    # a positive-to-zero limit transformation.

    assert followup["history"] == (
        source_result["history"][:0]
    ), (
        f"BUG: zero limit did not eliminate "
        f"source history for {mode}"
    )

    # MR-2: History listing reduction.

    assert followup["list_count"] == (
        source_result["list_count"] - 1
    ), (
        f"BUG: zero limit did not eliminate "
        f"history listing for {mode}"
    )

    # MR-3: Session initialization invariance.

    assert followup["create_count"] == (
        source_result["create_count"]
    )

    assert followup["session_id"] == (
        source_result["session_id"]
    )

    assert followup["create_args"] == (
        source_result["create_args"]
    )

    # Explicit initialization sanity check.

    assert followup["create_args"].kwargs == {
        "items": []
    }


# MR04-V2-R1: Explicit positive to explicit zero.

@pytest.mark.asyncio
async def test_mr04_v2_r1_explicit_zero(
    source_result,
):

    await verify_zero_transformation(
        source_result,
        "explicit_zero",
    )


# MR04-V2-R2: Explicit positive to settings zero.

@pytest.mark.asyncio
async def test_mr04_v2_r2_settings_zero(
    source_result,
):

    await verify_zero_transformation(
        source_result,
        "settings_zero",
    )


# MR04-V2-R3: Explicit zero overrides settings.

@pytest.mark.asyncio
async def test_mr04_v2_r3_override_zero(
    source_result,
):

    await verify_zero_transformation(
        source_result,
        "override_zero",
    )
