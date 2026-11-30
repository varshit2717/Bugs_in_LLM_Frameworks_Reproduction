
"""
BL-01: Conventional Testing for LlamaIndex
Qdrant Shard Identifier Preservation.

Historical PR:
https://github.com/run-llama/llama_index/pull/22169

Oracle: Explicit expected selector calls
Test cases: 3
Target aquery invocations: 3
External LLM required: No
"""

from unittest.mock import patch

import pytest

from qdrant_client import AsyncQdrantClient
from llama_index.core.schema import TextNode
from llama_index.core.vector_stores import VectorStoreQuery
from llama_index.vector_stores.qdrant import QdrantVectorStore


async def observe_selector_calls(identifier):

    client = AsyncQdrantClient(":memory:")

    try:
        store = QdrantVectorStore(
            collection_name="metamorphic_shard_22169",
            aclient=client,
            client=None,
        )

        node = TextNode(
            text="hello",
            id_="cccccccc-cccc-cccc-cccc-cccccccccccc",
            embedding=[1.0, 0.0],
        )

        await store.async_add([node])

        query = VectorStoreQuery(
            query_embedding=[1.0, 0.0],
            similarity_top_k=1,
        )

        with patch.object(
            store,
            "_generate_shard_key_selector",
            return_value=None,
        ) as selector:

            await store.aquery(
                query,
                shard_identifier=identifier,
            )

            return selector.call_args_list

    finally:
        await client.close()


# BL01-T1: Integer zero

@pytest.mark.asyncio
async def test_bl01_t1_zero_identifier():

    calls = await observe_selector_calls(0)

    assert calls == [((0,), {})]


# BL01-T2: Positive integer

@pytest.mark.asyncio
async def test_bl01_t2_positive_identifier():

    calls = await observe_selector_calls(1)

    assert calls == [((1,), {})]


# BL01-T3: String identifier

@pytest.mark.asyncio
async def test_bl01_t3_string_identifier():

    calls = await observe_selector_calls("shard-a")

    assert calls == [(("shard-a",), {})]
