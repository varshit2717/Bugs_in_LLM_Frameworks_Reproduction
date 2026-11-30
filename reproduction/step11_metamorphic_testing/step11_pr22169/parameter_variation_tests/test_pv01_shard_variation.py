
"""
PV01: Shard Identifier Parameter Sensitivity

Framework: LlamaIndex
Historical PR: 22169
Target: QdrantVectorStore.aquery()

Source input: integer 1

Parameter variations:
    6 integer identifiers
    4 string identifiers
    1 None control

Planned aquery invocations:
    1 shared source + 11 follow-ups = 12

Oracle: Hybrid
"""


import json

from unittest.mock import patch, call

import pytest
import pytest_asyncio

import llama_index.vector_stores.qdrant.base as target_module

from qdrant_client import AsyncQdrantClient

from llama_index.core.schema import TextNode

from llama_index.core.vector_stores import VectorStoreQuery

from llama_index.vector_stores.qdrant import QdrantVectorStore


# ==========================================
# 1. Parameter grid
# ==========================================

PARAMETERS = [
    pytest.param(0, id="P01_integer_zero"),
    pytest.param(1, id="P02_integer_one"),
    pytest.param(2, id="P03_integer_two"),
    pytest.param(5, id="P04_integer_five"),
    pytest.param(10, id="P05_integer_ten"),
    pytest.param(100, id="P06_integer_hundred"),
    pytest.param("0", id="P07_string_zero"),
    pytest.param("1", id="P08_string_one"),
    pytest.param("shard-a", id="P09_shard_a"),
    pytest.param("shard-b", id="P10_shard_b"),
    pytest.param(None, id="C01_none_control"),
]


# ==========================================
# 2. Observe selector behavior
# ==========================================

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


# ==========================================
# 3. Shared source execution
# ==========================================

@pytest_asyncio.fixture(
    scope="session",
    loop_scope="session",
)
async def source_calls():

    print(
        "TARGET_MODULE:",
        target_module.__file__,
    )

    observed = await observe_selector_calls(1)

    assert len(observed) == 1, (
        "SOURCE INVALID: incorrect call count"
    )

    assert observed[0].args == (1,), (
        "SOURCE INVALID: incorrect argument"
    )

    print(
        "PV01 SOURCE VALID:",
        repr(observed),
    )

    return observed


# ==========================================
# 4. Source-to-follow-up transformation
# ==========================================

def transform_calls(source, new_identifier):

    return [
        call(
            new_identifier,
            *observed.args[1:],
            **observed.kwargs,
        )
        for observed in source
    ]


# ==========================================
# 5. Parameterized metamorphic test
# ==========================================

@pytest.mark.asyncio
@pytest.mark.parametrize(
    "identifier",
    PARAMETERS,
)
async def test_pv01_shard_variation(
    identifier,
    source_calls,
    request,
):

    case_id = request.node.callspec.id

    if identifier is None:

        # Conventional no-shard control.
        expected = []

        oracle_type = "Explicit control"

    else:

        expected = transform_calls(
            source_calls,
            identifier,
        )

        oracle_type = "Metamorphic substitution"

    try:

        followup_calls = (
            await observe_selector_calls(identifier)
        )

    except Exception as exc:

        observation = {
            "Case_ID": case_id,
            "Identifier": identifier,
            "Identifier_Type": type(identifier).__name__,
            "Oracle_Type": oracle_type,
            "Source_Valid": True,
            "Followup_Completed": False,
            "Exception_Type": type(exc).__name__,
            "Exception_Message": str(exc),
            "Relation_Satisfied": None,
            "Oracle_Satisfied": None,
            "Outcome": "Execution_Error",
        }

        print(
            "PV01_OBSERVATION "
            + json.dumps(observation)
        )

        raise

    satisfied = (
        followup_calls == expected
    )

    observation = {
        "Case_ID": case_id,
        "Identifier": identifier,
        "Identifier_Type": type(identifier).__name__,
        "Oracle_Type": oracle_type,
        "Source_Valid": True,
        "Followup_Completed": True,
        "Source_Call_Count": len(source_calls),
        "Expected_Call_Count": len(expected),
        "Observed_Call_Count": len(followup_calls),
        "Source_Calls": repr(source_calls),
        "Expected_Calls": repr(expected),
        "Observed_Calls": repr(followup_calls),
        "Relation_Satisfied": (
            satisfied
            if identifier is not None
            else None
        ),
        "Oracle_Satisfied": satisfied,
        "Outcome": (
            "Passed"
            if satisfied
            else "Failed"
        ),
    }

    print(
        "PV01_OBSERVATION "
        + json.dumps(observation)
    )

    assert len(followup_calls) == len(expected), (
        f"PV01: selector call count changed "
        f"for identifier={identifier!r}"
    )

    assert followup_calls == expected, (
        f"PV01: selector argument mismatch "
        f"for identifier={identifier!r}"
    )
