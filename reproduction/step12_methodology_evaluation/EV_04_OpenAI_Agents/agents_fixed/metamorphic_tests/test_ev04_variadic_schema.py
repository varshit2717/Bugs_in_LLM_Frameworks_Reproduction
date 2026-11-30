
"""
EV-04: OpenAI Agents SDK Variadic Schema Preservation

Historical PR:
https://github.com/openai/openai-agents-python/pull/4655

T1: Nested schema equivalence
T2: Valid argument reconstruction
T3: Invalid flattened argument rejection
T4: Ordinary variadic argument control

No live LLM calls are required.
"""

import pytest

from pydantic import ValidationError
from agents.function_schema import function_schema


def tuple_variadic(*args: tuple[int, ...]) -> int:
    return sum(sum(group) for group in args)


def explicit_collection(args: list[tuple[int, ...]]) -> int:
    return sum(sum(group) for group in args)


def scalar_variadic(*args: int) -> int:
    return sum(args)


def make_schema(function):
    return function_schema(
        function,
        use_docstring_info=False,
    )


# EV04-T1: Nested schema equivalence

def test_ev04_t1_nested_schema_equivalence():
    source = make_schema(explicit_collection)
    followup = make_schema(tuple_variadic)

    source_items = (
        source.params_json_schema
        ["properties"]["args"]["items"]
    )

    followup_items = (
        followup.params_json_schema
        ["properties"]["args"]["items"]
    )

    assert source_items["type"] == "array"

    assert followup_items.get("type") == source_items["type"], (
        "BUG: variadic tuple structure was flattened"
    )

    assert followup_items["items"]["type"] == "integer"


# EV04-T2: Equivalent invocation results

def test_ev04_t2_argument_reconstruction():
    payload = {"args": [[1, 2], [3, 4]]}

    source = make_schema(explicit_collection)
    followup = make_schema(tuple_variadic)

    source_data = source.params_pydantic_model.model_validate(
        payload
    )

    followup_data = followup.params_pydantic_model.model_validate(
        payload
    )

    source_args, source_kwargs = source.to_call_args(
        source_data
    )

    followup_args, followup_kwargs = followup.to_call_args(
        followup_data
    )

    source_result = explicit_collection(
        *source_args, **source_kwargs
    )

    followup_result = tuple_variadic(
        *followup_args, **followup_kwargs
    )

    assert followup_result == source_result == 10


# EV04-T3: Invalid flattened argument rejection

def test_ev04_t3_flattened_arguments_rejected():
    source = make_schema(explicit_collection)
    followup = make_schema(tuple_variadic)

    invalid_payload = {"args": [1, 2, 3, 4]}

    with pytest.raises(ValidationError):
        source.params_pydantic_model.model_validate(
            invalid_payload
        )

    # Both equivalent argument structures must reject
    # incorrectly flattened input.

    with pytest.raises(ValidationError):
        followup.params_pydantic_model.model_validate(
            invalid_payload
        )


# EV04-T4: Ordinary variadic argument control

def test_ev04_t4_scalar_variadic_control():
    schema = make_schema(scalar_variadic)

    data = schema.params_pydantic_model.model_validate(
        {"args": [1, 2, 3, 4]}
    )

    args, kwargs = schema.to_call_args(data)

    assert scalar_variadic(*args, **kwargs) == 10

    items = schema.params_json_schema[
        "properties"
    ]["args"]["items"]

    assert items["type"] == "integer"
