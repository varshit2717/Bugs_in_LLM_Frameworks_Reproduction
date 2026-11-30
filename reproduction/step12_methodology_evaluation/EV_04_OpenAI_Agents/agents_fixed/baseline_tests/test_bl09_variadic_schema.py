
"""
BL-09: Conventional Testing for OpenAI Agents SDK
Variadic Schema Preservation.

Historical PR:
https://github.com/openai/openai-agents-python/pull/4655

Comparison experiment: EV-04

Oracle: Explicit expected outputs
Test cases: 7
External LLM required: No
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


# BL09-T1: Explicit collection schema

def test_bl09_t1_explicit_collection_schema():

    schema = make_schema(explicit_collection)

    items = schema.params_json_schema[
        "properties"
    ]["args"]["items"]

    assert items["type"] == "array"


# BL09-T2: Variadic tuple schema

def test_bl09_t2_variadic_tuple_schema():

    schema = make_schema(tuple_variadic)

    items = schema.params_json_schema[
        "properties"
    ]["args"]["items"]

    assert items["type"] == "array"
    assert items["items"]["type"] == "integer"


# BL09-T3: Explicit collection invocation

def test_bl09_t3_explicit_collection_invocation():

    schema = make_schema(explicit_collection)

    payload = {
        "args": [[1, 2], [3, 4]]
    }

    data = schema.params_pydantic_model.model_validate(
        payload
    )

    args, kwargs = schema.to_call_args(data)

    actual = explicit_collection(*args, **kwargs)

    assert actual == 10


# BL09-T4: Variadic tuple invocation

def test_bl09_t4_variadic_tuple_invocation():

    schema = make_schema(tuple_variadic)

    payload = {
        "args": [[1, 2], [3, 4]]
    }

    data = schema.params_pydantic_model.model_validate(
        payload
    )

    args, kwargs = schema.to_call_args(data)

    actual = tuple_variadic(*args, **kwargs)

    assert actual == 10


# BL09-T5: Invalid explicit collection input

def test_bl09_t5_invalid_explicit_collection():

    schema = make_schema(explicit_collection)

    invalid_payload = {
        "args": [1, 2, 3, 4]
    }

    with pytest.raises(ValidationError):

        schema.params_pydantic_model.model_validate(
            invalid_payload
        )


# BL09-T6: Invalid variadic tuple input

def test_bl09_t6_invalid_variadic_tuple():

    schema = make_schema(tuple_variadic)

    invalid_payload = {
        "args": [1, 2, 3, 4]
    }

    with pytest.raises(ValidationError):

        schema.params_pydantic_model.model_validate(
            invalid_payload
        )


# BL09-T7: Scalar variadic control

def test_bl09_t7_scalar_variadic_control():

    schema = make_schema(scalar_variadic)

    payload = {
        "args": [1, 2, 3, 4]
    }

    data = schema.params_pydantic_model.model_validate(
        payload
    )

    args, kwargs = schema.to_call_args(data)

    actual = scalar_variadic(*args, **kwargs)

    assert actual == 10

    items = schema.params_json_schema[
        "properties"
    ]["args"]["items"]

    assert items["type"] == "integer"
