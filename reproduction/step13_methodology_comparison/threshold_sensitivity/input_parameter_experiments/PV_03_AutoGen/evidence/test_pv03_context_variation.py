
"""
PV03: AutoGen Context Buffer Size Sensitivity

Historical PR: 6337

Shared source buffer size: 2

Eight buffered configurations
One default unbounded control

Oracle: Hybrid
External LLM required: No
"""

import json
import inspect

import pytest

from autogen_agentchat.agents import AssistantAgent

from autogen_core.model_context import (
    BufferedChatCompletionContext,
    UnboundedChatCompletionContext,
)

from autogen_ext.models.replay import (
    ReplayChatCompletionClient,
)


SOURCE_BUFFER_SIZE = 2


PARAMETERS = [

    pytest.param(1, id="P01_buffer_1"),
    pytest.param(2, id="P02_buffer_2"),
    pytest.param(3, id="P03_buffer_3"),
    pytest.param(5, id="P04_buffer_5"),
    pytest.param(8, id="P05_buffer_8"),
    pytest.param(10, id="P06_buffer_10"),
    pytest.param(20, id="P07_buffer_20"),
    pytest.param(50, id="P08_buffer_50"),

]


# ==========================================
# 1. Execute context round-trip
# ==========================================

def restore_context(buffer_size):

    if buffer_size is None:

        agent = AssistantAgent(
            name="pv03_agent",
            model_client=ReplayChatCompletionClient([]),
        )

        expected_type = (
            UnboundedChatCompletionContext
        )

    else:

        context = BufferedChatCompletionContext(
            buffer_size=buffer_size
        )

        agent = AssistantAgent(
            name="pv03_agent",
            model_client=ReplayChatCompletionClient([]),
            model_context=context,
        )

        expected_type = (
            BufferedChatCompletionContext
        )

    original_context = agent.model_context

    original_config = (
        original_context.dump_component()
    )

    construction_valid = (
        type(original_context) is expected_type
        and (
            buffer_size is None
            or original_config.config.get(
                "buffer_size"
            ) == buffer_size
        )
    )

    serialized_agent = agent.dump_component()

    serialized_context = (
        serialized_agent.config.get(
            "model_context"
        )
    )

    serialization_valid = (
        serialized_context
        == original_config.model_dump()
    )

    restored_agent = (
        AssistantAgent.load_component(
            serialized_agent
        )
    )

    restored_context = (
        restored_agent.model_context
    )

    restored_config = (
        restored_context.dump_component()
    )

    restored_buffer = (
        restored_config.config.get(
            "buffer_size"
        )
    )

    type_preserved = (
        type(restored_context)
        is type(original_context)
    )

    buffer_preserved = (
        restored_buffer == buffer_size
        if buffer_size is not None
        else None
    )

    provider_preserved = (
        restored_config.provider
        == original_config.provider
    )

    configuration_preserved = (
        restored_config == original_config
    )

    return {

        "Requested_Buffer_Size": buffer_size,

        "Construction_Valid": (
            construction_valid
        ),

        "Serialization_Valid": (
            serialization_valid
        ),

        "Original_Type": (
            type(original_context).__name__
        ),

        "Restored_Type": (
            type(restored_context).__name__
        ),

        "Original_Provider": (
            original_config.provider
        ),

        "Restored_Provider": (
            restored_config.provider
        ),

        "Original_Configuration": (
            original_config.model_dump()
        ),

        "Restored_Configuration": (
            restored_config.model_dump()
        ),

        "Restored_Buffer_Size": (
            restored_buffer
        ),

        "Type_Preserved": (
            type_preserved
        ),

        "Buffer_Preserved": (
            buffer_preserved
        ),

        "Provider_Preserved": (
            provider_preserved
        ),

        "Configuration_Preserved": (
            configuration_preserved
        ),

    }


# ==========================================
# 2. Shared source execution
# ==========================================

@pytest.fixture(scope="session")
def source_result():

    print(
        "TARGET_MODULE:",
        inspect.getfile(AssistantAgent),
    )

    source = restore_context(
        SOURCE_BUFFER_SIZE
    )

    print(
        "PV03_SOURCE "
        + json.dumps(source, default=str)
    )

    return source


# ==========================================
# 3. Evaluate buffered configurations
# ==========================================

@pytest.mark.parametrize(
    "buffer_size",
    PARAMETERS,
)
def test_pv03_buffer_variation(
    buffer_size,
    source_result,
    request,
):

    case_id = request.node.callspec.id

    source = source_result

    expected_delta = (
        buffer_size - SOURCE_BUFFER_SIZE
    )

    try:

        followup = restore_context(
            buffer_size
        )

    except Exception as exc:

        print(
            "PV03_OBSERVATION "
            + json.dumps({

                "Case_ID": case_id,

                "Buffer_Size": buffer_size,

                "Exception_Type": (
                    type(exc).__name__
                ),

                "Exception_Message": str(exc),

                "Outcome": "Execution_Error",

            })
        )

        raise

    # Input preconditions and restoration
    # correctness are evaluated separately.

    source_input_valid = all([

        source["Construction_Valid"],
        source["Serialization_Valid"],

    ])

    followup_input_valid = all([

        followup["Construction_Valid"],
        followup["Serialization_Valid"],

    ])

    source_restoration_valid = all([

        source["Type_Preserved"],
        source["Buffer_Preserved"],
        source["Provider_Preserved"],
        source["Configuration_Preserved"],

    ])

    followup_restoration_valid = all([

        followup["Type_Preserved"],
        followup["Buffer_Preserved"],
        followup["Provider_Preserved"],
        followup["Configuration_Preserved"],

    ])

    # Raw cross-execution provider equality.
    # This can be true even when both
    # restored context types are incorrect.

    provider_relation = (

        source["Restored_Provider"]

        == followup["Restored_Provider"]

    )

    source_buffer = (
        source["Restored_Buffer_Size"]
    )

    followup_buffer = (
        followup["Restored_Buffer_Size"]
    )

    numerical_relation_evaluable = (

        source_input_valid

        and followup_input_valid

        and source["Type_Preserved"]

        and followup["Type_Preserved"]

        and type(source_buffer) is int

        and type(followup_buffer) is int

    )

    if numerical_relation_evaluable:

        observed_delta = (
            followup_buffer - source_buffer
        )

        numerical_relation = (
            observed_delta == expected_delta
        )

    else:

        observed_delta = None

        numerical_relation = None

    complete_pass = all([

        source_input_valid,

        followup_input_valid,

        source_restoration_valid,

        followup_restoration_valid,

        provider_relation,

        numerical_relation is True,

    ])

    # ======================================
    # 4. Classify observed behavior
    # ======================================

    if not source_input_valid:

        classification = (
            "Invalid_Source_Input"
        )

    elif not followup_input_valid:

        classification = (
            "Invalid_Followup_Input"
        )

    elif (

        not source["Type_Preserved"]

        or not followup["Type_Preserved"]

    ):

        classification = (
            "Context_Type_Lost"
        )

    elif (

        not source["Buffer_Preserved"]

        or not followup["Buffer_Preserved"]

    ):

        classification = (
            "Buffer_Configuration_Lost"
        )

    elif not numerical_relation_evaluable:

        classification = (
            "Relation_Not_Evaluable"
        )

    elif not numerical_relation:

        classification = (
            "Numerical_Relation_Violation"
        )

    elif not complete_pass:

        classification = (
            "Configuration_Oracle_Violation"
        )

    else:

        classification = "Passed"

    # ======================================
    # 5. Structured observation
    # ======================================

    observation = {

        "Case_ID": case_id,

        "Case_Type": "Buffered",

        "Source_Buffer_Size": (
            SOURCE_BUFFER_SIZE
        ),

        "Buffer_Size": buffer_size,

        "Expected_Delta": expected_delta,

        "Observed_Delta": observed_delta,

        "Source_Input_Valid": (
            source_input_valid
        ),

        "Followup_Input_Valid": (
            followup_input_valid
        ),

        "Source_Restoration_Valid": (
            source_restoration_valid
        ),

        "Followup_Restoration_Valid": (
            followup_restoration_valid
        ),

        "Source_Restored_Type": (
            source["Restored_Type"]
        ),

        "Followup_Restored_Type": (
            followup["Restored_Type"]
        ),

        "Source_Restored_Buffer": (
            source_buffer
        ),

        "Followup_Restored_Buffer": (
            followup_buffer
        ),

        "Source_Type_Preserved": (
            source["Type_Preserved"]
        ),

        "Followup_Type_Preserved": (
            followup["Type_Preserved"]
        ),

        "Source_Buffer_Preserved": (
            source["Buffer_Preserved"]
        ),

        "Followup_Buffer_Preserved": (
            followup["Buffer_Preserved"]
        ),

        "Source_Config_Preserved": (
            source["Configuration_Preserved"]
        ),

        "Followup_Config_Preserved": (
            followup["Configuration_Preserved"]
        ),

        "Provider_Relation_Satisfied": (
            provider_relation
        ),

        "Numerical_Relation_Evaluable": (
            numerical_relation_evaluable
        ),

        "Numerical_Relation_Satisfied": (
            numerical_relation
        ),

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

        "PV03_OBSERVATION "

        + json.dumps(
            observation,
            default=str,
        )
    )

    # ======================================
    # 6. Final assertions
    # ======================================

    assert source_input_valid, (
        "Invalid source construction "
        "or serialization"
    )

    assert followup_input_valid, (
        "Invalid follow-up construction "
        "or serialization"
    )

    assert source["Type_Preserved"], (
        "BUG: source context type lost"
    )

    assert followup["Type_Preserved"], (
        "BUG: follow-up context type lost"
    )

    assert source["Buffer_Preserved"], (
        "BUG: source buffer size lost"
    )

    assert followup["Buffer_Preserved"], (
        "BUG: follow-up buffer size lost"
    )

    assert numerical_relation_evaluable

    assert numerical_relation is True, (
        "BUG: buffer transformation "
        "difference not preserved"
    )

    assert provider_relation

    assert source_restoration_valid

    assert followup_restoration_valid


# ==========================================
# 7. Default context control
# ==========================================

def test_pv03_default_context_control():

    result = restore_context(None)

    # Record default serialization equality
    # without assuming the agent must serialize
    # its implicit default context explicitly.

    complete_pass = all([

        result["Construction_Valid"],

        result["Type_Preserved"],

        result["Provider_Preserved"],

        result["Configuration_Preserved"],

    ])

    observation = {

        "Case_ID": "C01_default_context",

        "Case_Type": "Explicit_Control",

        "Buffer_Size": None,

        "Followup_Restored_Type": (
            result["Restored_Type"]
        ),

        "Followup_Type_Preserved": (
            result["Type_Preserved"]
        ),

        "Followup_Config_Preserved": (
            result["Configuration_Preserved"]
        ),

        "Numerical_Relation_Evaluable": False,

        "Numerical_Relation_Satisfied": None,

        "Control_Details": result,

        "Classification": (

            "Passed"
            if complete_pass
            else "Default_Context_Control_Failed"

        ),

        "Outcome": (

            "Passed"
            if complete_pass
            else "Failed"

        ),

    }

    print(

        "PV03_OBSERVATION "

        + json.dumps(
            observation,
            default=str,
        )
    )

    assert complete_pass

