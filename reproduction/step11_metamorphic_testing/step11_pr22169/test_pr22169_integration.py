"""Optional full-library regression/MR test for a checked-out LlamaIndex revision.

Run within a compatible LlamaIndex Qdrant integration environment with pytest,
pytest-asyncio, llama-index-core, llama-index-vector-stores-qdrant and qdrant-client.
The checked-out integration must be installed in editable mode. No API keys needed.
"""
from unittest.mock import patch
import pytest
from qdrant_client import AsyncQdrantClient
from llama_index.core.schema import TextNode
from llama_index.core.vector_stores import VectorStoreQuery
from llama_index.vector_stores.qdrant import QdrantVectorStore


@pytest.mark.asyncio
@pytest.mark.parametrize('identifier', [0, 1, 'shard-a'])
async def test_explicit_shard_identifier_is_forwarded(identifier):
    client = AsyncQdrantClient(':memory:')
    store = QdrantVectorStore(collection_name='metamorphic_shard_22169',
                              aclient=client, client=None)
    node = TextNode(text='hello', id_='cccccccc-cccc-cccc-cccc-cccccccccccc',
                    embedding=[1.0, 0.0])
    await store.async_add([node])
    query = VectorStoreQuery(query_embedding=[1.0, 0.0], similarity_top_k=1)
    with patch.object(store, '_generate_shard_key_selector', return_value=None) as selector:
        await store.aquery(query, shard_identifier=identifier)
        selector.assert_called_once_with(identifier)
