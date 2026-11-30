
"""
BL-08: Conventional Testing for CrewAI CLI Rendering.

Historical PR:
https://github.com/crewAIInc/crewAI/pull/7435

Comparison experiment: EV-03

Oracle: Explicit expected output
Test cases: 8
Direct target-function invocation budget: 8
External LLM required: No
"""

import json

from crewai_cli.crew_run_tui import (
    _try_parse_structured,
    _format_json_in_text,
)


# BL08-T1: Valid list parsing

def test_bl08_t1_valid_list():

    text = "[1, 2, 3]"

    expected = [1, 2, 3]

    actual = _try_parse_structured(text)

    assert actual == expected


# BL08-T2: Ellipsis list rejection

def test_bl08_t2_ellipsis_list():

    text = "[...]"

    actual = _try_parse_structured(text)

    assert actual is None


# BL08-T3: Valid dictionary parsing

def test_bl08_t3_valid_dictionary():

    text = "{'status': 'ok'}"

    expected = {"status": "ok"}

    actual = _try_parse_structured(text)

    assert actual == expected


# BL08-T4: Nonserializable dictionary rejection

def test_bl08_t4_non_serializable_dictionary():

    text = "{'status': ...}"

    actual = _try_parse_structured(text)

    assert actual is None


# BL08-T5: Valid streamed-output formatting

def test_bl08_t5_valid_streamed_output():

    text = "pandas,[1, 2, 3]"

    actual = _format_json_in_text(text)

    assert "pandas," in actual


# BL08-T6: Safe rendering fallback

def test_bl08_t6_rendering_fallback():

    text = "pandas,[...]"

    expected = "pandas,[...]"

    actual = _format_json_in_text(text)

    assert actual == expected


# BL08-T7: Valid JSON parsing

def test_bl08_t7_valid_json_parsing():

    text = '{"status": "ok", "count": 2}'

    expected = {
        "status": "ok",
        "count": 2,
    }

    actual = _try_parse_structured(text)

    assert actual == expected


# BL08-T8: Valid JSON formatting

def test_bl08_t8_valid_json_formatting():

    text = '{"status": "ok", "count": 2}'

    expected = {
        "status": "ok",
        "count": 2,
    }

    actual = _format_json_in_text(text)

    assert isinstance(actual, str)
    assert json.loads(actual) == expected
