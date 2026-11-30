
"""
PV02: AutoGen Tool-Call Parameter Sensitivity

Historical PR: 5509
Target: AssistantAgent tool-result association

Parameters:
    Tool-call count
    Argument repetition
    Permutation
    Tool-call identifier configuration

Oracle: Hybrid

Deterministic replay; no external LLM required.
"""

import json
import inspect

import pytest

from autogen_agentchat.agents import AssistantAgent

from autogen_agentchat.messages import (
    ToolCallSummaryMessage,
    ToolCallExecutionEvent,
)

from autogen_core import FunctionCall

from autogen_core.models import (
    CreateResult,
    RequestUsage,
)

from autogen_ext.models.replay import (
    ReplayChatCompletionClient,
)


# ==========================================
# 1. Parameter generation
# ==========================================

def unique_arguments(count):

    return tuple(
        f"item-{i}"
        for i in range(1, count + 1)
    )


def reverse_order(count):

    return tuple(
        reversed(range(count))
    )


def rotate_left(count):

    return tuple(
        list(range(1, count)) + [0]
    )


def identity_order(count):

    return tuple(range(count))


def permute(values, permutation):

    return [
        values[index]
        for index in permutation
    ]


PARAMETERS = [

    pytest.param(
        unique_arguments(1),
        "empty",
        identity_order(1),
        "identity",
        "unique",
        id="P01_one_call",
    ),

    pytest.param(
        unique_arguments(2),
        "empty",
        reverse_order(2),
        "reverse",
        "unique",
        id="P02_two_calls",
    ),

    pytest.param(
        unique_arguments(3),
        "empty",
        reverse_order(3),
        "reverse",
        "unique",
        id="P03_three_calls",
    ),

    pytest.param(
        unique_arguments(5),
        "empty",
        reverse_order(5),
        "reverse",
        "unique",
        id="P04_five_calls",
    ),

    pytest.param(
        unique_arguments(10),
        "empty",
        reverse_order(10),
        "reverse",
        "unique",
        id="P05_ten_calls",
    ),

    pytest.param(
        unique_arguments(3),
        "empty",
        rotate_left(3),
        "left_rotation",
        "unique",
        id="P06_three_rotation",
    ),

    pytest.param(
        unique_arguments(5),
        "empty",
        rotate_left(5),
        "left_rotation",
        "unique",
        id="P07_five_rotation",
    ),

    pytest.param(
        unique_arguments(10),
        "empty",
        rotate_left(10),
        "left_rotation",
        "unique",
        id="P08_ten_rotation",
    ),

    pytest.param(
        ("alpha", "alpha", "beta"),
        "empty",
        reverse_order(3),
        "reverse",
        "partially_repeated",
        id="P09_repeated_arguments",
    ),

    pytest.param(
        ("alpha", "alpha", "alpha"),
        "empty",
        reverse_order(3),
        "reverse",
        "all_identical",
        id="P10_identical_arguments",
    ),

    pytest.param(
        unique_arguments(3),
        "empty",
        identity_order(3),
        "identity",
        "unique",
        id="C01_identity_control",
    ),

    pytest.param(
        unique_arguments(3),
        "unique",
        reverse_order(3),
        "reverse",
        "unique",
        id="C02_unique_ids_three",
    ),

    pytest.param(
        unique_arguments(10),
        "unique",
        reverse_order(10),
        "reverse",
        "unique",
        id="C03_unique_ids_ten",
    ),
]


# ==========================================
# 2. Deterministic tool
# ==========================================

async def distinct_tool(input: str) -> str:

    return f"result:{input}"


# ==========================================
# 3. Execute actual AutoGen agent
# ==========================================

async def execute_tool_requests(
    order,
    call_ids,
):

    assert len(order) == len(call_ids)

    calls = [

        FunctionCall(
            id=call_id,
            name="distinct_tool",
            arguments=json.dumps({
                "input": item
            }),
        )

        for item, call_id in zip(
            order,
            call_ids,
        )
    ]

    client = ReplayChatCompletionClient([

        CreateResult(
            content=calls,
            finish_reason="function_calls",
            usage=RequestUsage(
                prompt_tokens=1,
                completion_tokens=1,
            ),
            cached=False,
        )
    ])

    client._model_info[
        "function_calling"
    ] = True

    try:

        agent = AssistantAgent(
            "pv02_assistant",
            model_client=client,
            tools=[distinct_tool],
        )

        run = await agent.run(
            task=(
                "execute all independent "
                "tool requests"
            )
        )

        summaries = [

            message

            for message in run.messages

            if isinstance(
                message,
                ToolCallSummaryMessage,
            )
        ]

        execution = [

            message

            for message in run.messages

            if isinstance(
                message,
                ToolCallExecutionEvent,
            )
        ]

        assert len(summaries) == 1

        assert len(execution) == 1

        summary_results = (
            summaries[0].content.splitlines()
        )

        execution_results = [

            result.content

            for result in execution[0].content
        ]

        return (
            summary_results,
            execution_results,
        )

    finally:

        close_method = getattr(client, "close", None)

        if callable(close_method):

            result = close_method()

            if inspect.isawaitable(result):

                await result


# ==========================================
# 4. Shared source cache
# ==========================================

@pytest.fixture(scope="session")
def source_cache():

    print(
        "TARGET_MODULE:",
        inspect.getfile(AssistantAgent),
    )

    cache = {}

    yield cache

    print(
        "PV02 UNIQUE CACHED SOURCES:",
        len(cache),
    )


def get_call_ids(count, id_mode):

    if id_mode == "empty":

        return tuple(
            "" for _ in range(count)
        )

    if id_mode == "unique":

        return tuple(
            f"call-{i}"
            for i in range(count)
        )

    raise ValueError(
        f"Invalid ID mode: {id_mode}"
    )


# ==========================================
# 5. Parameterized metamorphic tests
# ==========================================

@pytest.mark.asyncio

@pytest.mark.parametrize(

    (
        "source_order",
        "id_mode",
        "permutation",
        "transformation",
        "argument_pattern",
    ),

    PARAMETERS,
)

async def test_pv02_tool_variation(

    source_order,
    id_mode,
    permutation,
    transformation,
    argument_pattern,
    source_cache,
    request,

):

    case_id = request.node.callspec.id

    count = len(source_order)

    source_ids = get_call_ids(
        count,
        id_mode,
    )

    cache_key = (
        source_order,
        source_ids,
    )

    source_reused = (
        cache_key in source_cache
    )

    followup_order = tuple(
        permute(
            source_order,
            permutation,
        )
    )

    followup_ids = tuple(
        permute(
            source_ids,
            permutation,
        )
    )

    # Keep tool IDs attached to their
    # corresponding requests.

    expected_source = [

        f"result:{item}"

        for item in source_order
    ]

    expected_followup = [

        f"result:{item}"

        for item in followup_order
    ]

    stage = "Source"

    try:

        if not source_reused:

            source_cache[cache_key] = (
                await execute_tool_requests(
                    source_order,
                    source_ids,
                )
            )

        source_summary, source_execution = (
            source_cache[cache_key]
        )

        stage = "Followup"

        followup_summary, followup_execution = (
            await execute_tool_requests(
                followup_order,
                followup_ids,
            )
        )

    except Exception as exc:

        print(

            "PV02_OBSERVATION "

            + json.dumps({

                "Case_ID": case_id,
                "Tool_Call_Count": count,
                "ID_Mode": id_mode,
                "Argument_Pattern": argument_pattern,
                "Transformation": transformation,
                "Failure_Stage": stage,
                "Exception_Type": type(exc).__name__,
                "Exception_Message": str(exc),
                "Outcome": "Execution_Error",

            })
        )

        raise

    # ======================================
    # 6. Evaluate all assertions separately
    # ======================================

    source_execution_valid = (

        source_execution == expected_source
    )

    followup_execution_valid = (

        followup_execution == expected_followup
    )

    source_summary_correct = (

        source_summary == expected_source
    )

    followup_summary_correct = (

        followup_summary == expected_followup
    )

    summary_relation_satisfied = (

        followup_summary

        == permute(
            source_summary,
            permutation,
        )
    )

    execution_relation_satisfied = (

        followup_execution

        == permute(
            source_execution,
            permutation,
        )
    )

    source_consistency = (

        source_summary == source_execution
    )

    followup_consistency = (

        followup_summary == followup_execution
    )

    def count_mismatches(actual, expected):

        return (

            sum(
                a != b

                for a, b in zip(
                    actual,
                    expected,
                )
            )

            + abs(
                len(actual) - len(expected)
            )
        )

    source_mismatches = count_mismatches(

        source_summary,
        expected_source,
    )

    followup_mismatches = count_mismatches(

        followup_summary,
        expected_followup,
    )

    complete_pass = all([

        source_execution_valid,
        followup_execution_valid,
        source_summary_correct,
        followup_summary_correct,
        summary_relation_satisfied,
        execution_relation_satisfied,
        source_consistency,
        followup_consistency,

    ])

    # ======================================
    # 7. Classify failure mechanism
    # ======================================

    if not source_execution_valid:

        classification = (
            "Invalid_Source_Execution"
        )

    elif not followup_execution_valid:

        classification = (
            "Invalid_Followup_Execution"
        )

    elif (

        not summary_relation_satisfied

        and (
            not source_summary_correct
            or not followup_summary_correct
        )

    ):

        classification = (
            "Summary_Relation_Violation"
        )

    elif (

        summary_relation_satisfied

        and (
            not source_summary_correct
            or not followup_summary_correct
        )

    ):

        classification = (
            "Defect_Masked_By_Relation"
        )

    elif not complete_pass:

        classification = (
            "Other_Oracle_Violation"
        )

    else:

        classification = "Passed"

    # ======================================
    # 8. Structured observation
    # ======================================

    observation = {

        "Case_ID": case_id,

        "Tool_Call_Count": count,

        "Argument_Pattern": argument_pattern,

        "ID_Mode": id_mode,

        "Transformation": transformation,

        "Permutation": list(permutation),

        "Source_Order": list(source_order),

        "Followup_Order": list(followup_order),

        "Source_IDs": list(source_ids),

        "Followup_IDs": list(followup_ids),

        "Source_Reused": source_reused,

        "Source_Execution_Valid": (
            source_execution_valid
        ),

        "Followup_Execution_Valid": (
            followup_execution_valid
        ),

        "Source_Summary_Correct": (
            source_summary_correct
        ),

        "Followup_Summary_Correct": (
            followup_summary_correct
        ),

        "Source_Summary": source_summary,

        "Followup_Summary": followup_summary,

        "Source_Execution": source_execution,

        "Followup_Execution": followup_execution,

        "Summary_Relation_Satisfied": (
            summary_relation_satisfied
        ),

        "Execution_Relation_Satisfied": (
            execution_relation_satisfied
        ),

        "Source_Consistency": (
            source_consistency
        ),

        "Followup_Consistency": (
            followup_consistency
        ),

        "Source_Summary_Mismatches": (
            source_mismatches
        ),

        "Followup_Summary_Mismatches": (
            followup_mismatches
        ),

        "Followup_Mismatch_pct": round(

            followup_mismatches
            / count * 100,

            2,
        ),

        "Classification": classification,

        "Outcome": (

            "Passed"

            if complete_pass

            else "Failed"
        ),

    }

    print(

        "PV02_OBSERVATION "

        + json.dumps(observation)
    )

    # ======================================
    # 9. Final pytest assertions
    # ======================================

    assert source_execution_valid, (
        "SOURCE INVALID: tool execution"
    )

    assert followup_execution_valid, (
        "FOLLOWUP INVALID: tool execution"
    )

    assert summary_relation_satisfied, (
        "BUG: summary permutation relation "
        "violated"
    )

    assert execution_relation_satisfied, (
        "Tool execution permutation violated"
    )

    assert source_summary_correct, (
        "BUG: incorrect source summary"
    )

    assert followup_summary_correct, (
        "BUG: incorrect follow-up summary"
    )

    assert source_consistency

    assert followup_consistency
