
"""
EV-03: CrewAI CLI Rendering Metamorphic Tests
Historical PR: crewAIInc/crewAI #7435

T1: Non-serializable Ellipsis list rejection
T2: Non-serializable dictionary rejection
T3: Safe streamed-output fallback
T4: Valid JSON formatting control
"""

import json

from crewai_cli.crew_run_tui import (
    _try_parse_structured,
    _format_json_in_text,
)


# EV03-T1: Ellipsis list must be rejected safely
def test_ev03_t1_ellipsis_list():
    source = "[1, 2, 3]"
    followup = "[...]"

    assert _try_parse_structured(source) == [1, 2, 3]

    # The transformed literal cannot be JSON serialized.
    # It should be rejected rather than passed to the renderer.
    assert _try_parse_structured(followup) is None


# EV03-T2: Dictionary containing Ellipsis
def test_ev03_t2_non_serializable_dictionary():
    source = "{'status': 'ok'}"
    followup = "{'status': ...}"

    assert _try_parse_structured(source) == {"status": "ok"}

    assert _try_parse_structured(followup) is None


# EV03-T3: Streamed output must not crash
def test_ev03_t3_rendering_fallback():
    source = "pandas,[1, 2, 3]"
    followup = "pandas,[...]"

    # Valid structured content can be formatted.
    formatted_source = _format_json_in_text(source)
    assert "pandas," in formatted_source

    # Non-serializable content must remain safe text.
    formatted_followup = _format_json_in_text(followup)

    assert formatted_followup == followup


# EV03-T4: Valid JSON formatting control
def test_ev03_t4_valid_json_control():
    source = '{"status": "ok", "count": 2}'

    parsed = _try_parse_structured(source)
    assert parsed == {"status": "ok", "count": 2}

    formatted = _format_json_in_text(source)

    assert json.loads(formatted) == parsed
    assert isinstance(formatted, str)
