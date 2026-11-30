
"""
PV04: OpenAI Agents SDK History Limit Sensitivity

Historical PR: 4365

Parameters:
    Available history size
    Explicit history limit
    Session settings limit
    Explicit argument precedence

Oracle: Hybrid
External API requests: 0
"""

import json
import inspect

from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.memory.openai_conversations_session import (
    OpenAIConversationsSession,
)

from agents.memory.session_settings import (
    SessionSettings,
)


SESSION_ID = "pv04-session-id"


# ==========================================
# 1. Parameter grid
# ==========================================

PARAMETERS = [

    pytest.param(
        10, 0, None, "explicit",
        id="P01_explicit_zero",
    ),

    pytest.param(
        10, 1, None, "explicit",
        id="P02_explicit_one",
    ),

    pytest.param(
        10, 2, None, "explicit",
        id="P03_explicit_two",
    ),

    pytest.param(
        10, 5, None, "explicit",
        id="P04_explicit_five",
    ),

    pytest.param(
        10, 10, None, "explicit",
        id="P05_explicit_ten",
    ),

    pytest.param(
        10, 20, None, "explicit",
        id="P06_explicit_twenty",
    ),

    pytest.param(
        10, None, 0, "settings",
        id="P07_settings_zero",
    ),

    pytest.param(
        10, None, 1, "settings",
        id="P08_settings_one",
    ),

    pytest.param(
        10, None, 5, "settings",
        id="P09_settings_five",
    ),

    pytest.param(
        10, None, 20, "settings",
        id="P10_settings_twenty",
    ),

    pytest.param(
        10, 0, 5, "override",
        id="P11_override_zero",
    ),

    pytest.param(
        10, 2, 5, "override",
        id="P12_override_two",
    ),

    pytest.param(
        10, 5, 0, "override",
        id="P13_override_positive",
    ),

    pytest.param(
        0, 0, None, "explicit",
        id="P14_empty_history",
    ),

    pytest.param(
        1, 0, None, "explicit",
        id="P15_one_history",
    ),

    pytest.param(
        5, 0, None, "explicit",
        id="P16_five_history",
    ),

    pytest.param(
        20, 0, None, "explicit",
        id="P17_twenty_history",
    ),

    pytest.param(
        10, None, None, "default",
        id="C01_default_limit",
    ),

]


# ==========================================
# 2. Generate deterministic history
# ==========================================

def make_history(size):

    return [

        {
            "role": "user",
            "content": f"message-{index}",
        }

        for index in range(1, size + 1)

    ]


# ==========================================
# 3. Asynchronous history iterator
# ==========================================

class AsyncItems:

    def __init__(self, items, tracker):

        self.items = items

        self.tracker = tracker

    def __aiter__(self):

        self._iterator = iter(self.items)

        return self

    async def __anext__(self):

        try:

            item = next(self._iterator)

            self.tracker["yielded"] += 1

            return item

        except StopIteration:

            raise StopAsyncIteration


# ==========================================
# 4. Mock OpenAI client
# ==========================================

def mock_client(history_size):

    client = MagicMock()

    tracker = {"yielded": 0}

    history = make_history(history_size)

    client.conversations.create = AsyncMock(

        return_value=MagicMock(
            id=SESSION_ID
        )

    )

    def list_items(**kwargs):

        order = kwargs.get("order")

        if order == "asc":

            ordered_history = history

        elif order == "desc":

            ordered_history = list(
                reversed(history)
            )

        else:

            raise ValueError(
                f"Unexpected order: {order}"
            )

        items = []

        for message in ordered_history:

            item = MagicMock()

            item.model_dump.return_value = (
                dict(message)
            )

            items.append(item)

        # The mock exposes all available items.
        # The framework enforces the total limit.
        #
        # At limit=0, items remain available,
        # matching the historical MR04 test setup.

        return AsyncItems(items, tracker)

    client.conversations.items.list = MagicMock(
        side_effect=list_items
    )

    return client, tracker


# ==========================================
# 5. Execute real historical get_items()
# ==========================================

async def observe_history(
    history_size,
    explicit_limit,
    settings_limit,
):

    client, tracker = mock_client(
        history_size
    )

    kwargs = {
        "openai_client": client,
    }

    if settings_limit is not None:

        kwargs["session_settings"] = (
            SessionSettings(
                limit=settings_limit
            )
        )

    session = OpenAIConversationsSession(
        **kwargs
    )

    if explicit_limit is None:

        history = await session.get_items()

    else:

        history = await session.get_items(
            limit=explicit_limit
        )

    listing = client.conversations.items.list

    creation = client.conversations.create

    return {

        "History": history,

        "History_Length": len(history),

        "List_Count": listing.call_count,

        "Create_Count": creation.await_count,

        "Items_Yielded": tracker["yielded"],

        "Session_ID": session.session_id,

        "List_Args": [

            dict(call.kwargs)

            for call in listing.call_args_list

        ],

        "Create_Args": [

            dict(call.kwargs)

            for call in creation.await_args_list

        ],

    }


# ==========================================
# 6. Independent expected behavior
# ==========================================

def expected_limit(
    explicit_limit,
    settings_limit,
):

    # Do not call the framework's own
    # resolve_session_limit in our oracle.

    if explicit_limit is not None:

        return explicit_limit

    return settings_limit


def expected_history(history_size, limit):

    history = make_history(history_size)

    if limit is None:

        return history

    if limit == 0:

        return []

    return history[-limit:]


def expected_listing_arguments(limit):

    if limit == 0:

        return []

    if limit is None:

        return [

            {
                "conversation_id": SESSION_ID,
                "order": "asc",
            }

        ]

    return [

        {
            "conversation_id": SESSION_ID,
            "limit": limit,
            "order": "desc",
        }

    ]


def session_initialization_valid(result):

    return all([

        result["Create_Count"] == 1,

        result["Session_ID"] == SESSION_ID,

        result["Create_Args"] == [
            {"items": []}
        ],

    ])


# ==========================================
# 7. Shared source executions
# ==========================================

@pytest.fixture(scope="session")
def source_cache():

    print(
        "TARGET_MODULE:",
        inspect.getfile(
            OpenAIConversationsSession
        ),
    )

    cache = {}

    yield cache

    print(
        "PV04 UNIQUE CACHED SOURCES:",
        len(cache),
    )


# ==========================================
# 8. Parameterized hybrid tests
# ==========================================

@pytest.mark.asyncio

@pytest.mark.parametrize(

    (
        "history_size",
        "explicit_limit",
        "settings_limit",
        "mode",
    ),

    PARAMETERS,

)

async def test_pv04_history_variation(

    history_size,
    explicit_limit,
    settings_limit,
    mode,
    source_cache,
    request,

):

    case_id = request.node.callspec.id

    limit = expected_limit(
        explicit_limit,
        settings_limit,
    )

    # The source uses a positive limit
    # covering the complete history.
    #
    # For empty history, source limit=1.

    source_limit = max(
        history_size,
        1,
    )

    source_reused = (
        history_size in source_cache
    )

    stage = "Source"

    try:

        if not source_reused:

            source_cache[history_size] = (

                await observe_history(

                    history_size,
                    source_limit,
                    None,

                )

            )

        source = source_cache[history_size]

        stage = "Followup"

        followup = await observe_history(

            history_size,

            explicit_limit,

            settings_limit,

        )

    except Exception as exc:

        print(

            "PV04_OBSERVATION "

            + json.dumps({

                "Case_ID": case_id,

                "History_Size": history_size,

                "Mode": mode,

                "Explicit_Limit": explicit_limit,

                "Settings_Limit": settings_limit,

                "Effective_Limit": limit,

                "Failure_Stage": stage,

                "Exception_Type": (
                    type(exc).__name__
                ),

                "Exception_Message": str(exc),

                "Outcome": "Execution_Error",

            })

        )

        raise

    # ======================================
    # 9. Source validity
    # ======================================

    source_valid = all([

        source["History"]
        == make_history(history_size),

        source["History_Length"]
        == history_size,

        source["List_Count"] == 1,

        source["List_Args"]
        == expected_listing_arguments(
            source_limit
        ),

        source["Items_Yielded"]
        == history_size,

        session_initialization_valid(
            source
        ),

    ])

    # ======================================
    # 10. Explicit output oracle
    # ======================================

    expected = expected_history(
        history_size,
        limit,
    )

    history_count_correct = (

        followup["History_Length"]

        == len(expected)

    )

    history_content_correct = (

        followup["History"]

        == expected

    )

    # ======================================
    # 11. Metamorphic history relation
    # ======================================

    if limit is None:

        expected_transformed_history = (
            source["History"]
        )

    elif limit == 0:

        expected_transformed_history = (
            source["History"][:0]
        )

    else:

        expected_transformed_history = (
            source["History"][-limit:]
        )

    history_relation_satisfied = (

        followup["History"]

        == expected_transformed_history

    )

    # ======================================
    # 12. Dependency interaction oracle
    # ======================================

    expected_list_count = (
        0 if limit == 0 else 1
    )

    listing_count_correct = (

        followup["List_Count"]

        == expected_list_count

    )

    listing_arguments_correct = (

        followup["List_Args"]

        == expected_listing_arguments(limit)

    )

    expected_items_yielded = len(expected)

    yielded_count_correct = (

        followup["Items_Yielded"]

        == expected_items_yielded

    )

    # Cross-execution listing relation.

    expected_listing_delta = (

        -1 if limit == 0 else 0

    )

    observed_listing_delta = (

        followup["List_Count"]

        - source["List_Count"]

    )

    listing_relation_satisfied = (

        observed_listing_delta

        == expected_listing_delta

    )

    # ======================================
    # 13. Initialization invariance
    # ======================================

    initialization_relation = all([

        followup["Create_Count"]
        == source["Create_Count"],

        followup["Session_ID"]
        == source["Session_ID"],

        followup["Create_Args"]
        == source["Create_Args"],

    ])

    initialization_correct = (
        session_initialization_valid(
            followup
        )
    )

    output_oracle_satisfied = all([

        history_count_correct,

        history_content_correct,

    ])

    interaction_oracle_satisfied = all([

        listing_count_correct,

        listing_arguments_correct,

        yielded_count_correct,

    ])

    complete_pass = all([

        source_valid,

        output_oracle_satisfied,

        history_relation_satisfied,

        interaction_oracle_satisfied,

        listing_relation_satisfied,

        initialization_relation,

        initialization_correct,

    ])

    # ======================================
    # 14. Classify failure mechanism
    # ======================================

    if not source_valid:

        classification = "Invalid_Source"

    elif (

        not output_oracle_satisfied

        and not interaction_oracle_satisfied

    ):

        classification = (
            "Output_And_Interaction_Violation"
        )

    elif (

        output_oracle_satisfied

        and not interaction_oracle_satisfied

    ):

        classification = (
            "Interaction_Only_Violation"
        )

    elif not output_oracle_satisfied:

        classification = (
            "Output_Only_Violation"
        )

    elif not complete_pass:

        classification = (
            "Other_Oracle_Violation"
        )

    else:

        classification = "Passed"

    # ======================================
    # 15. Structured observation
    # ======================================

    observation = {

        "Case_ID": case_id,

        "Mode": mode,

        "History_Size": history_size,

        "Explicit_Limit": explicit_limit,

        "Settings_Limit": settings_limit,

        "Effective_Limit": limit,

        "Source_Limit": source_limit,

        "Source_Reused": source_reused,

        "Source_Valid": source_valid,

        "Expected_History_Count": (
            len(expected)
        ),

        "Observed_History_Count": (
            followup["History_Length"]
        ),

        "History_Count_Correct": (
            history_count_correct
        ),

        "History_Content_Correct": (
            history_content_correct
        ),

        "History_Relation_Satisfied": (
            history_relation_satisfied
        ),

        "Expected_List_Count": (
            expected_list_count
        ),

        "Observed_List_Count": (
            followup["List_Count"]
        ),

        "Listing_Count_Correct": (
            listing_count_correct
        ),

        "Listing_Arguments_Correct": (
            listing_arguments_correct
        ),

        "Expected_Listing_Delta": (
            expected_listing_delta
        ),

        "Observed_Listing_Delta": (
            observed_listing_delta
        ),

        "Listing_Relation_Satisfied": (
            listing_relation_satisfied
        ),

        "Expected_Items_Yielded": (
            expected_items_yielded
        ),

        "Observed_Items_Yielded": (
            followup["Items_Yielded"]
        ),

        "Yielded_Count_Correct": (
            yielded_count_correct
        ),

        "Initialization_Relation_Satisfied": (
            initialization_relation
        ),

        "Initialization_Correct": (
            initialization_correct
        ),

        "Output_Oracle_Satisfied": (
            output_oracle_satisfied
        ),

        "Interaction_Oracle_Satisfied": (
            interaction_oracle_satisfied
        ),

        "Hybrid_Oracle_Satisfied": (
            complete_pass
        ),

        "Expected_History": expected,

        "Source_Details": source,

        "Followup_Details": followup,

        "Classification": classification,

        "Outcome": (

            "Passed"

            if complete_pass

            else "Failed"

        ),

    }

    print(

        "PV04_OBSERVATION "

        + json.dumps(observation)

    )

    # ======================================
    # 16. Final test assertions
    # ======================================

    assert source_valid, (
        "Invalid source execution"
    )

    assert history_count_correct, (
        "BUG: incorrect returned history count"
    )

    assert history_content_correct, (
        "BUG: incorrect returned history content"
    )

    assert history_relation_satisfied, (
        "BUG: history transformation violated"
    )

    assert listing_count_correct, (
        "BUG: incorrect history listing count"
    )

    assert listing_arguments_correct, (
        "BUG: incorrect history listing arguments"
    )

    assert yielded_count_correct, (
        "BUG: incorrect iterator consumption"
    )

    assert listing_relation_satisfied, (
        "BUG: listing transformation violated"
    )

    assert initialization_relation

    assert initialization_correct

    assert complete_pass

