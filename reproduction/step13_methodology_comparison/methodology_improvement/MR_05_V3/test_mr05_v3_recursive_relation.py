
"""
MR-05-V2: Improved Metamorphic Testing
for CrewAI Recursive Schema Handling.

Historical PR:
https://github.com/crewAIInc/crewAI/pull/5500

Relation: Recursive-reference substitution consistency

Metamorphic test cases: 3
Non-recursive control cases: 1
Planned direct utility invocations: 7
External LLM required: No
"""

from copy import deepcopy

from crewai.utilities.pydantic_schema_utils import (
    resolve_refs,
    create_model_from_schema,
    sanitize_tool_params_for_openai_strict,
)



SOURCE_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {
            "type": "string"
        },
        "children": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string"
                    },
                    "children": {
                        "type": "array",
                        "items": {
                            "type": "object"
                        },
                    },
                },
                "required": ["name"],
            },
        },
    },
    "required": ["name"],
}



NON_RECURSIVE_CONTROL = {
    "$defs": {
        "Person": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "age": {"type": "integer"},
            },
        }
    },
    "$ref": "#/$defs/Person",
}


COMMON_PAYLOAD = {
    "name": "root",
    "children": [
        {
            "name": "child",
            "children": [],
        }
    ],
}



def make_followup_schema():

    node = deepcopy(SOURCE_SCHEMA)

    node["properties"]["children"]["items"] = {
        "$ref": "#/$defs/Node"
    }

    return {
        "$defs": {
            "Node": node
        },
        "$ref": "#/$defs/Node",
    }



def child_schema(schema):

    return schema["properties"][
        "children"
    ]["items"]


# MR05-V2-R1:
# Preserve object types under recursive substitution.


def test_mr05_v3_r1_reference_substitution():

    source = resolve_refs(
        deepcopy(SOURCE_SCHEMA)
    )

    source_child = child_schema(source)

    assert source_child.get("type") == "object"

    print("R1: SOURCE VALID")

    followup = resolve_refs(
        make_followup_schema()
    )

    followup_child = child_schema(followup)

    assert followup_child.get("type") == (
        source_child.get("type")
    ), "BUG: recursive child object type changed"

    assert followup.get("type") == (
        source.get("type")
    )

    assert followup["properties"]["name"] == (
        source["properties"]["name"]
    )



# MR05-V2-R2:
# Preserve validation of common nested data.


def test_mr05_v3_r2_model_validation():

    source_model = create_model_from_schema(
        deepcopy(SOURCE_SCHEMA),
        model_name="Node",
    )

    source_instance = source_model(
        **deepcopy(COMMON_PAYLOAD)
    )

    source_output = source_instance.model_dump()

    assert source_output["name"] == "root"

    assert len(source_output["children"]) == 1

    assert source_output["children"][0][
        "name"
    ] == "child"

    print("R2: SOURCE VALID")

    followup_model = create_model_from_schema(
        make_followup_schema(),
        model_name="Node",
    )

    followup_instance = followup_model(
        **deepcopy(COMMON_PAYLOAD)
    )

    followup_output = followup_instance.model_dump()

    assert followup_output["name"] == (
        source_output["name"]
    )

    assert len(followup_output["children"]) == (
        len(source_output["children"])
    )

    assert followup_output["children"][0][
        "name"
    ] == source_output["children"][0]["name"]

    assert followup_instance.children[0].name == (
        source_output["children"][0]["name"]
    )



# MR05-V2-R3:
# Preserve strict schema child object types.


def test_mr05_v3_r3_strict_sanitization():

    source = sanitize_tool_params_for_openai_strict(
        deepcopy(SOURCE_SCHEMA)
    )

    source_child = child_schema(source)

    assert source_child.get("type") == "object"

    print("R3: SOURCE VALID")

    followup = sanitize_tool_params_for_openai_strict(
        make_followup_schema()
    )

    followup_child = child_schema(followup)

    assert followup_child.get("type") == (
        source_child.get("type")
    ), "BUG: strict sanitization changed child type"

    assert followup.get("type") == (
        source.get("type")
    )



# MR05-V2-C1:
# Preserve the original non-recursive control.

def test_mr05_v2_non_recursive_control():

    resolved = resolve_refs(
        deepcopy(NON_RECURSIVE_CONTROL)
    )

    assert resolved["type"] == "object"

    assert (
        resolved["properties"]["name"]["type"]
        == "string"
    )

    assert (
        resolved["properties"]["age"]["type"]
        == "integer"
    )
