
"""
MR-01-V2: Improved Metamorphic Testing for
LlamaIndex Qdrant Shard Identifier Preservation.

Historical PR:
https://github.com/run-llama/llama_index/pull/22169

Relation: Shard identifier substitution consistency
Metamorphic relations: 2
Target aquery invocation budget: 3

Preserves the original MR-01 experiment separately.
"""

from unittest.mock import patch, call

import pytest
import pytest_asyncio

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

            return list(selector.call_args_list)

    finally:
        await client.close()


# Execute the source input once per test session.

@pytest_asyncio.fixture(
    scope="session",
    loop_scope="session",
)
async def source_calls():

    return await observe_selector_calls(1)


# Transform the observed source calls.

def transform_calls(source, new_identifier):

    return [
        call(
            new_identifier,
            *observed.args[1:],
            **observed.kwargs,
        )
        for observed in source
    ]


# MR01-V2-R1: Positive integer to zero

@pytest.mark.asyncio
async def test_mr01_v2_r1_zero_substitution(source_calls):

    followup_calls = await observe_selector_calls(0)

    # Source sanity check prevents vacuous satisfaction.
    assert len(source_calls) == 1
    assert source_calls[0].args == (1,)

    # MR: preserve selector invocation count.
    assert len(followup_calls) == len(source_calls), (
        "BUG: zero identifier changed selector call count"
    )

    # MR: preserve behavior under argument substitution.
    assert followup_calls == transform_calls(
        source_calls, 0
    )


# MR01-V2-R2: Positive integer to string

@pytest.mark.asyncio
async def test_mr01_v2_r2_string_substitution(source_calls):

    followup_calls = await observe_selector_calls(
        "shard-a"
    )

    # Source sanity check.
    assert len(source_calls) == 1
    assert source_calls[0].args == (1,)

    # MR: preserve selector invocation count.
    assert len(followup_calls) == len(source_calls)

    # MR: preserve behavior under argument substitution.
    assert followup_calls == transform_calls(
        source_calls, "shard-a"
    )
