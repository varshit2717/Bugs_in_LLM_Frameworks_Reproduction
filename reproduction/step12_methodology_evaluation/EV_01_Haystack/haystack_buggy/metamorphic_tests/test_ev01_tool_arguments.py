
"""
EV-01: Metamorphic testing for Haystack tool-call parsing.

PR: https://github.com/deepset-ai/haystack/pull/12790

T1: JSON string vs dictionary equivalence
T2: Empty JSON vs empty dictionary equivalence
T3: Nested tool argument equivalence
T4: Valid JSON-string control
"""

import json
from copy import deepcopy

from haystack.dataclasses import ChatMessage


def make_message(arguments):
    """Create an OpenAI-style assistant tool-call message."""
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": "call_ev01",
                "type": "function",
                "function": {
                    "name": "get_weather",
                    "arguments": arguments,
                },
            }
        ],
    }


def parse_arguments(arguments):
    """Return parsed arguments from a Haystack ChatMessage."""
    message = ChatMessage.from_openai_dict_format(
        make_message(deepcopy(arguments))
    )

    assert message.tool_call is not None
    return message.tool_call.arguments


def test_ev01_t1_dict_json_equivalence():
    """T1: Equivalent dictionary and JSON inputs should match."""
    values = {"location": "Berlin", "units": "metric"}

    source_result = parse_arguments(json.dumps(values))
    followup_result = parse_arguments(values)

    assert source_result == followup_result


def test_ev01_t2_empty_argument_equivalence():
    """T2: Empty JSON objects and dictionaries should match."""
    source_result = parse_arguments("{}")
    followup_result = parse_arguments({})

    assert source_result == followup_result == {}


def test_ev01_t3_nested_argument_equivalence():
    """T3: Nested arguments should retain their meaning."""
    values = {
        "location": "Montreal",
        "options": {
            "days": 3,
            "units": "metric",
        },
        "alerts": ["rain", "snow"],
    }

    source_result = parse_arguments(json.dumps(values))
    followup_result = parse_arguments(values)

    assert source_result == followup_result
    assert followup_result["options"]["days"] == 3


def test_ev01_t4_valid_json_control():
    """T4: Ordinary JSON-string arguments should still work."""
    values = {"location": "Toronto"}

    result = parse_arguments(json.dumps(values))

    assert result == values
