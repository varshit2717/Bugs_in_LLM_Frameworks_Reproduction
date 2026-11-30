
"""
BL-05: Conventional Testing for CrewAI
Recursive Schema Handling.

Historical PR:
https://github.com/crewAIInc/crewAI/pull/5500

Comparison experiment: MR-05

Oracle: Explicit expected schema and model properties
Behavioral test cases: 4
Direct target utility invocations: 4
External LLM required: No
"""

from copy import deepcopy

from crewai.utilities.pydantic_schema_utils import (
    resolve_refs,
    create_model_from_schema,
    sanitize_tool_params_for_openai_strict,
)


RECURSIVE_SCHEMA = {
    "$defs": {
        "Node": {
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
    },
    "$ref": "#/$defs/Node",
}


NON_RECURSIVE_SCHEMA = {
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
        }
    },
    "$ref": "#/$defs/Person",
}


# BL05-T1: Recursive reference resolution.

def test_bl05_t1_recursive_reference_resolution():

    resolved = resolve_refs(
        deepcopy(RECURSIVE_SCHEMA)
    )

    recursive_child = (
        resolved["properties"]["children"]["items"]
    )

    assert recursive_child != {}

    assert recursive_child.get("type") == "object"


# BL05-T2: Recursive model construction.

def test_bl05_t2_recursive_model_construction():

    model = create_model_from_schema(
        deepcopy(RECURSIVE_SCHEMA),
        model_name="Node",
    )

    instance = model(
        name="root",
        children=[
            {
                "name": "child",
                "children": [],
            }
        ],
    )

    assert instance.name == "root"

    assert len(instance.children) == 1

    assert instance.children[0].name == "child"


# BL05-T3: Strict schema sanitization.

def test_bl05_t3_strict_schema_sanitization():

    sanitized = sanitize_tool_params_for_openai_strict(
        deepcopy(RECURSIVE_SCHEMA)
    )

    recursive_child = (
        sanitized["properties"]["children"]["items"]
    )

    assert recursive_child != {}

    assert recursive_child.get("type") == "object"


# BL05-T4: Non-recursive control.

def test_bl05_t4_non_recursive_control():

    resolved = resolve_refs(
        deepcopy(NON_RECURSIVE_SCHEMA)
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
