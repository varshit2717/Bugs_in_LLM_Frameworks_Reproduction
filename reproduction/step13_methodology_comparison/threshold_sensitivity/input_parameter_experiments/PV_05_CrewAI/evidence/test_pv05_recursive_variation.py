
"""
PV05: CrewAI Recursive Schema Sensitivity

Historical PR: 5500
Based on MR05-V3.

R1: Schema reference resolution
R2: Nested payload validation
R3: Strict schema sanitization
C01: Nonrecursive reference control

Behavioral configurations: 14
External LLM required: No
"""

import inspect
import json
import random

from copy import deepcopy

import pytest

from crewai.utilities.pydantic_schema_utils import (
    resolve_refs,
    create_model_from_schema,
    sanitize_tool_params_for_openai_strict,
)


random.seed(42)


SCHEMA_DEPTHS = [2, 3, 5, 10]

PAYLOAD_DEPTHS = [1, 2, 3, 5, 10]


# ==========================================
# 1. Generate finite inline schema
# ==========================================

def make_inline_schema(depth):

    if depth < 1:
        raise ValueError("Depth must be positive")

    child_schema = (

        make_inline_schema(depth - 1)

        if depth > 1

        else {"type": "object"}

    )

    return {

        "type": "object",

        "properties": {

            "name": {
                "type": "string"
            },

            "children": {

                "type": "array",

                "items": child_schema,

            },

        },

        "required": ["name"],

    }


# ==========================================
# 2. Generate recursive schema
# ==========================================

def make_recursive_schema():

    node = {

        "type": "object",

        "properties": {

            "name": {
                "type": "string"
            },

            "children": {

                "type": "array",

                "items": {
                    "$ref": "#/$defs/Node"
                },

            },

        },

        "required": ["name"],

    }

    return {

        "$defs": {
            "Node": node
        },

        "$ref": "#/$defs/Node",

    }


# ==========================================
# 3. Generate nested payload
# ==========================================

def make_payload(depth, level=1):

    return {

        "name": f"node-{level}",

        "children": [

            make_payload(
                depth - 1,
                level + 1,
            )

        ] if depth > 1 else [],

    }


# ==========================================
# 4. Inspect schema properties
# ==========================================

def schema_signature(schema):

    properties = schema.get(
        "properties", {}
    )

    children = properties.get(
        "children", {}
    )

    child = children.get(
        "items", {}
    )

    child_properties = child.get(
        "properties", {}
    )

    return {

        "Root_Type": schema.get("type"),

        "Name_Type": properties.get(
            "name", {}
        ).get("type"),

        "Children_Type": children.get(
            "type"
        ),

        "Child_Type": child.get("type"),

        "Child_Name_Type": (
            child_properties.get(
                "name", {}
            ).get("type")
        ),

    }


def valid_signature(signature):

    return all([

        signature["Root_Type"] == "object",

        signature["Name_Type"] == "string",

        signature["Children_Type"] == "array",

        signature["Child_Type"] == "object",

    ])


# ==========================================
# 5. Inspect validated nested payload
# ==========================================

def inspect_payload(output):

    names = []

    current = output

    valid = True

    while True:

        if not isinstance(current, dict):

            valid = False
            break

        name = current.get("name")

        if not isinstance(name, str):

            valid = False
            break

        names.append(name)

        children = current.get("children")

        if not isinstance(children, list):

            valid = False
            break

        if not children:
            break

        if len(children) != 1:

            valid = False
            break

        current = children[0]

    return {

        "Valid_Structure": valid,

        "Observed_Depth": len(names),

        "Node_Names": names,

    }


def inspect_model_nodes(instance, depth):

    current = instance

    names = []

    for level in range(depth):

        # Require model attributes rather than
        # silently accepting dictionaries.

        if not hasattr(current, "name"):

            return False, names

        if not hasattr(current, "children"):

            return False, names

        names.append(current.name)

        children = current.children

        if not isinstance(children, list):

            return False, names

        if level == depth - 1:

            return (
                len(children) == 0,
                names,
            )

        if len(children) != 1:

            return False, names

        current = children[0]

    return False, names


# ==========================================
# 6. Safely execute target operations
# ==========================================

def attempt(operation):

    try:

        return {

            "Completed": True,

            "Value": operation(),

            "Exception_Type": None,

            "Exception_Message": None,

        }

    except Exception as exc:

        return {

            "Completed": False,

            "Value": None,

            "Exception_Type": type(exc).__name__,

            "Exception_Message": str(exc),

        }


# ==========================================
# 7. Cache identical recursive operations
# ==========================================

@pytest.fixture(scope="session")
def recursive_cache():

    print(

        "TARGET_MODULE:",

        inspect.getfile(resolve_refs),

    )

    cache = {}

    yield cache

    print(

        "PV05 CACHED RECURSIVE OPERATIONS:",

        sorted(cache.keys()),

    )


def cached_operation(cache, key, operation):

    reused = key in cache

    if not reused:

        cache[key] = attempt(operation)

    return cache[key], reused


def emit(observation):

    print(

        "PV05_OBSERVATION "

        + json.dumps(
            observation,
            default=str,
        )

    )


# ==========================================
# 8. Common structural experiment
# ==========================================

def evaluate_schema_transformation(

    depth,
    utility,
    group,
    case_id,
    cache,

):

    source_schema = make_inline_schema(
        depth
    )

    source_result = attempt(

        lambda: utility(
            deepcopy(source_schema)
        )

    )

    followup_result, reused = cached_operation(

        cache,

        group,

        lambda: utility(
            make_recursive_schema()
        ),

    )

    source_signature = (

        schema_signature(
            source_result["Value"]
        )

        if source_result["Completed"]

        else None

    )

    followup_signature = (

        schema_signature(
            followup_result["Value"]
        )

        if followup_result["Completed"]

        else None

    )

    source_valid = (

        source_result["Completed"]

        and valid_signature(
            source_signature
        )

    )

    followup_valid = (

        followup_result["Completed"]

        and valid_signature(
            followup_signature
        )

    )

    relation_evaluable = (

        source_valid

        and followup_result["Completed"]

    )

    if relation_evaluable:

        relation_satisfied = all(

            followup_signature[field]
            == source_signature[field]

            for field in [

                "Root_Type",

                "Name_Type",

                "Children_Type",

                "Child_Type",

            ]

        )

    else:

        relation_satisfied = None

    complete_pass = (

        source_valid

        and followup_valid

        and relation_satisfied is True

    )

    if not source_valid:

        classification = "Invalid_Source"

    elif not followup_result["Completed"]:

        classification = (
            "Followup_Utility_Exception"
        )

    elif not followup_valid:

        classification = (
            "Schema_Structure_Lost"
        )

    elif relation_satisfied is False:

        classification = (
            "Structural_Relation_Violation"
        )

    else:

        classification = "Passed"

    emit({

        "Case_ID": case_id,

        "Group": group,

        "Schema_Depth": depth,

        "Payload_Depth": None,

        "Source_Completed": (
            source_result["Completed"]
        ),

        "Source_Valid": source_valid,

        "Followup_Completed": (
            followup_result["Completed"]
        ),

        "Followup_Valid": followup_valid,

        "Followup_Reused": reused,

        "Relation_Evaluable": (
            relation_evaluable
        ),

        "Relation_Satisfied": (
            relation_satisfied
        ),

        "Source_Signature": (
            source_signature
        ),

        "Followup_Signature": (
            followup_signature
        ),

        "Source_Exception_Type": (
            source_result["Exception_Type"]
        ),

        "Source_Exception_Message": (
            source_result["Exception_Message"]
        ),

        "Followup_Exception_Type": (
            followup_result["Exception_Type"]
        ),

        "Followup_Exception_Message": (
            followup_result["Exception_Message"]
        ),

        "Classification": classification,

        "Outcome": (

            "Passed"
            if complete_pass
            else "Failed"

        ),

    })

    assert source_valid, (
        "Invalid inline source schema"
    )

    assert followup_result["Completed"], (
        str(followup_result["Exception_Message"])
    )

    assert followup_valid, (
        "BUG: recursive schema structure lost"
    )

    assert relation_satisfied is True, (
        "BUG: structural relation violated"
    )


# ==========================================
# 9. R1: Reference resolution
# ==========================================

@pytest.mark.parametrize(

    "depth",

    [

        pytest.param(
            depth,
            id=f"R1_depth_{depth}",
        )

        for depth in SCHEMA_DEPTHS

    ],

)

def test_pv05_reference_resolution(

    depth,
    recursive_cache,
    request,

):

    evaluate_schema_transformation(

        depth=depth,

        utility=resolve_refs,

        group="R1_Resolve_Refs",

        case_id=request.node.callspec.id,

        cache=recursive_cache,

    )


# ==========================================
# 10. R2: Nested model validation
# ==========================================

@pytest.mark.parametrize(

    "depth",

    [

        pytest.param(
            depth,
            id=f"R2_depth_{depth}",
        )

        for depth in PAYLOAD_DEPTHS

    ],

)

def test_pv05_model_validation(

    depth,
    recursive_cache,
    request,

):

    payload = make_payload(depth)

    # Retain at least two inline node levels
    # to match the previously verified setup.

    schema_depth = max(depth, 2)

    source_model_result = attempt(

        lambda: create_model_from_schema(

            make_inline_schema(
                schema_depth
            ),

            model_name="Node",

        )

    )

    followup_model_result, reused = (

        cached_operation(

            recursive_cache,

            "R2_Create_Model",

            lambda: create_model_from_schema(

                make_recursive_schema(),

                model_name="Node",

            ),

        )

    )

    def validate_model(model):

        instance = model(
            **deepcopy(payload)
        )

        output = instance.model_dump()

        structure = inspect_payload(
            output
        )

        typed_nodes, typed_names = (

            inspect_model_nodes(
                instance,
                depth,
            )

        )

        return {

            "Payload": output,

            "Structure": structure,

            "Typed_Nodes_Valid": typed_nodes,

            "Typed_Node_Names": typed_names,

        }

    source_validation = (

        attempt(

            lambda: validate_model(

                source_model_result["Value"]

            )

        )

        if source_model_result["Completed"]

        else source_model_result

    )

    followup_validation = (

        attempt(

            lambda: validate_model(

                followup_model_result["Value"]

            )

        )

        if followup_model_result["Completed"]

        else followup_model_result

    )

    expected_names = [

        f"node-{level}"

        for level in range(1, depth + 1)

    ]

    def output_valid(result):

        if not result["Completed"]:
            return False

        value = result["Value"]

        structure = value["Structure"]

        return all([

            structure["Valid_Structure"],

            structure["Observed_Depth"] == depth,

            structure["Node_Names"]
            == expected_names,

            value["Typed_Nodes_Valid"],

            value["Typed_Node_Names"]
            == expected_names,

            value["Payload"] == payload,

        ])

    source_valid = output_valid(
        source_validation
    )

    followup_valid = output_valid(
        followup_validation
    )

    relation_evaluable = (

        source_valid

        and followup_validation["Completed"]

    )

    if relation_evaluable:

        relation_satisfied = (

            followup_validation["Value"]["Payload"]

            == source_validation["Value"]["Payload"]

        )

    else:

        relation_satisfied = None

    complete_pass = (

        source_valid

        and followup_valid

        and relation_satisfied is True

    )

    if not source_valid:

        classification = "Invalid_Source"

    elif not followup_model_result["Completed"]:

        classification = (
            "Followup_Model_Construction_Exception"
        )

    elif not followup_validation["Completed"]:

        classification = (
            "Followup_Payload_Validation_Exception"
        )

    elif not followup_valid:

        classification = (
            "Nested_Payload_Or_Type_Lost"
        )

    elif not relation_satisfied:

        classification = (
            "Payload_Relation_Violation"
        )

    else:

        classification = "Passed"

    emit({

        "Case_ID": request.node.callspec.id,

        "Group": "R2_Model_Validation",

        "Schema_Depth": schema_depth,

        "Payload_Depth": depth,

        "Source_Model_Completed": (
            source_model_result["Completed"]
        ),

        "Source_Completed": (
            source_validation["Completed"]
        ),

        "Source_Valid": source_valid,

        "Followup_Model_Completed": (
            followup_model_result["Completed"]
        ),

        "Followup_Completed": (
            followup_validation["Completed"]
        ),

        "Followup_Valid": followup_valid,

        "Followup_Reused": reused,

        "Relation_Evaluable": (
            relation_evaluable
        ),

        "Relation_Satisfied": (
            relation_satisfied
        ),

        "Expected_Payload": payload,

        "Source_Details": (
            source_validation["Value"]
        ),

        "Followup_Details": (
            followup_validation["Value"]
        ),

        "Source_Exception_Type": (
            source_validation["Exception_Type"]
        ),

        "Source_Exception_Message": (
            source_validation["Exception_Message"]
        ),

        "Followup_Exception_Type": (
            followup_validation["Exception_Type"]
        ),

        "Followup_Exception_Message": (
            followup_validation["Exception_Message"]
        ),

        "Classification": classification,

        "Outcome": (

            "Passed"
            if complete_pass
            else "Failed"

        ),

    })

    assert source_valid, (
        "Invalid inline source model or payload"
    )

    assert followup_model_result["Completed"], (
        str(followup_model_result["Exception_Message"])
    )

    assert followup_validation["Completed"], (
        str(followup_validation["Exception_Message"])
    )

    assert followup_valid, (
        "BUG: nested payload or model type lost"
    )

    assert relation_satisfied is True


# ==========================================
# 11. R3: Strict schema sanitization
# ==========================================

@pytest.mark.parametrize(

    "depth",

    [

        pytest.param(
            depth,
            id=f"R3_depth_{depth}",
        )

        for depth in SCHEMA_DEPTHS

    ],

)

def test_pv05_strict_sanitization(

    depth,
    recursive_cache,
    request,

):

    evaluate_schema_transformation(

        depth=depth,

        utility=(
            sanitize_tool_params_for_openai_strict
        ),

        group="R3_Strict_Sanitization",

        case_id=request.node.callspec.id,

        cache=recursive_cache,

    )


# ==========================================
# 12. Nonrecursive reference control
# ==========================================

def test_pv05_nonrecursive_control():

    schema = {

        "$defs": {

            "Person": {

                "type": "object",

                "properties": {

                    "name": {
                        "type": "string"
                    },

                    "age": {
                        "type": "integer"
                    },

                },

            },

        },

        "$ref": "#/$defs/Person",

    }

    result = attempt(

        lambda: resolve_refs(
            deepcopy(schema)
        )

    )

    resolved = result["Value"]

    valid = (

        result["Completed"]

        and resolved.get("type") == "object"

        and resolved.get(
            "properties", {}
        ).get(
            "name", {}
        ).get("type") == "string"

        and resolved.get(
            "properties", {}
        ).get(
            "age", {}
        ).get("type") == "integer"

    )

    emit({

        "Case_ID": "C01_nonrecursive_control",

        "Group": "Explicit_Control",

        "Schema_Depth": None,

        "Payload_Depth": None,

        "Followup_Completed": (
            result["Completed"]
        ),

        "Followup_Valid": valid,

        "Relation_Evaluable": False,

        "Relation_Satisfied": None,

        "Followup_Exception_Type": (
            result["Exception_Type"]
        ),

        "Followup_Exception_Message": (
            result["Exception_Message"]
        ),

        "Classification": (

            "Passed"

            if valid

            else "Nonrecursive_Control_Failed"

        ),

        "Outcome": (

            "Passed"

            if valid

            else "Failed"

        ),

    })

    assert valid
