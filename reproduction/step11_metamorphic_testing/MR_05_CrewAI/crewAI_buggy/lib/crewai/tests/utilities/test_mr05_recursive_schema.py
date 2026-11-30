
from copy import deepcopy

from crewai.utilities.pydantic_schema_utils import resolve_refs


def test_mr05_recursive_type_preservation():
    """
    MR05-T1: Recursive Type Preservation.

    Adding a recursive child reference must not
    remove the object's schema type.
    """

    schema = {
        "$defs": {
            "Node": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "children": {
                        "type": "array",
                        "items": {
                            "$ref": "#/$defs/Node"
                        },
                    },
                },
            }
        },
        "$ref": "#/$defs/Node",
    }

    resolved = resolve_refs(deepcopy(schema))

    recursive_child = resolved["properties"]["children"]["items"]

    assert recursive_child != {}, (
        "BUG DETECTED: recursive schema degraded to {}"
    )

    assert recursive_child.get("type") == "object", (
        "BUG DETECTED: recursive object type not preserved"
    )


"""
MR-05: Metamorphic Testing of CrewAI Recursive MCP Schemas

Historical PR: https://github.com/crewAIInc/crewAI/pull/5500

MR05-T1: Recursive type preservation
MR05-T2: Recursive model construction
MR05-T3: Strict schema sanitization
MR05-T4: Non-recursive control

Run the identical tests on buggy and fixed revisions.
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
                "name": {"type": "string"},
                "children": {
                    "type": "array",
                    "items": {"$ref": "#/$defs/Node"},
                },
            },
            "required": ["name"],
        }
    },
    "$ref": "#/$defs/Node",
}


# -------------------------------------------------
# MR05-T1: Recursive type preservation
# -------------------------------------------------

def test_mr05_recursive_type_preservation():
    """
    Recursive references must preserve object types.
    """

    resolved = resolve_refs(deepcopy(RECURSIVE_SCHEMA))

    recursive_child = resolved["properties"]["children"]["items"]

    assert recursive_child != {}, (
        "BUG DETECTED: recursive schema degraded to {}"
    )

    assert recursive_child.get("type") == "object", (
        "BUG DETECTED: recursive object type was not preserved"
    )


# -------------------------------------------------
# MR05-T2: Recursive model construction
# -------------------------------------------------

def test_mr05_recursive_model_construction():
    """
    Adding recursive children must not prevent
    construction and validation of a valid model.
    """

    model = create_model_from_schema(
        deepcopy(RECURSIVE_SCHEMA),
        model_name="Node",
    )

    instance = model(
        name="root",
        children=[
            {"name": "child", "children": []}
        ],
    )

    assert instance.name == "root"
    assert len(instance.children) == 1

    assert instance.children[0].name == "child"


# -------------------------------------------------
# MR05-T3: Strict schema sanitization
# -------------------------------------------------

def test_mr05_strict_schema_sanitization():
    """
    Strict schema sanitization must not erase
    the type of recursive child objects.
    """

    sanitized = sanitize_tool_params_for_openai_strict(
        deepcopy(RECURSIVE_SCHEMA)
    )

    recursive_child = (
        sanitized["properties"]["children"]["items"]
    )

    assert recursive_child != {}, (
        "BUG DETECTED: strict sanitization lost recursive type"
    )

    assert recursive_child.get("type") == "object", (
        "BUG DETECTED: invalid recursive schema type"
    )


# -------------------------------------------------
# MR05-T4: Non-recursive control
# -------------------------------------------------

def test_mr05_non_recursive_control():
    """
    Ordinary non-recursive schemas must continue
    to resolve correctly.
    """

    schema = {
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

    resolved = resolve_refs(deepcopy(schema))

    assert resolved["type"] == "object"
    assert resolved["properties"]["name"]["type"] == "string"
    assert resolved["properties"]["age"]["type"] == "integer"
