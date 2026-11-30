
"""
BL-06: Conventional testing baseline for Haystack.

Historical PR:
https://github.com/deepset-ai/haystack/pull/12790

Comparison experiment: EV-01

Oracle: Explicit expected output
Framework invocation budget: 7
External LLM required: No
"""

import json
from copy import deepcopy

from haystack.dataclasses import ChatMessage


def make_message(arguments):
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
    message = ChatMessage.from_openai_dict_format(
        make_message(deepcopy(arguments))
    )

    assert message.tool_call is not None

    return message.tool_call.arguments


# BL06-T1: Normal JSON input

def test_bl06_t1_valid_json():

    arguments = '{"location": "Berlin", "units": "metric"}'

    expected = {
        "location": "Berlin",
        "units": "metric",
    }

    actual = parse_arguments(arguments)

    assert actual == expected


# BL06-T2: Normal dictionary input

def test_bl06_t2_valid_dictionary():

    arguments = {
        "location": "Berlin",
        "units": "metric",
    }

    expected = {
        "location": "Berlin",
        "units": "metric",
    }

    actual = parse_arguments(arguments)

    assert actual == expected


# BL06-T3: Empty JSON input

def test_bl06_t3_empty_json():

    actual = parse_arguments("{}")

    assert actual == {}


# BL06-T4: Empty dictionary input

def test_bl06_t4_empty_dictionary():

    actual = parse_arguments({})

    assert actual == {}


# BL06-T5: Nested JSON input

def test_bl06_t5_nested_json():

    arguments = json.dumps({
        "location": "Montreal",
        "options": {
            "days": 3,
            "units": "metric",
        },
        "alerts": ["rain", "snow"],
    })

    expected = {
        "location": "Montreal",
        "options": {
            "days": 3,
            "units": "metric",
        },
        "alerts": ["rain", "snow"],
    }

    actual = parse_arguments(arguments)

    assert actual == expected


# BL06-T6: Nested dictionary input

def test_bl06_t6_nested_dictionary():

    arguments = {
        "location": "Montreal",
        "options": {
            "days": 3,
            "units": "metric",
        },
        "alerts": ["rain", "snow"],
    }

    expected = {
        "location": "Montreal",
        "options": {
            "days": 3,
            "units": "metric",
        },
        "alerts": ["rain", "snow"],
    }

    actual = parse_arguments(arguments)

    assert actual == expected


# BL06-T7: Simple JSON control

def test_bl06_t7_simple_json():

    arguments = '{"location": "Toronto"}'

    expected = {
        "location": "Toronto",
    }

    actual = parse_arguments(arguments)

    assert actual == expected

