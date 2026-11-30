
"""
BL-10: Conventional Testing for LlamaIndex
Default Argument Handling.

Historical PR:
https://github.com/run-llama/llama_index/pull/20839

Comparison experiment: EV-05

Oracle: Explicit expected outputs
Test cases: 8
Tool invocation budget: 8
External LLM required: No
"""

import pytest

from pydantic import Field
from llama_index.core.tools import FunctionTool


def get_weather(
    city: str = Field(default="Berlin")
) -> str:
    return city


def calculate(
    quantity: int = Field(default=3),
    price: int = Field(default=5),
) -> int:
    return quantity * price


async def get_status(
    status: str = Field(default="ready")
) -> str:
    return status


# BL10-T1: Explicit string default

def test_bl10_t1_explicit_string_default():

    tool = FunctionTool.from_defaults(fn=get_weather)

    actual = tool.call(city="Berlin").raw_output

    assert actual == "Berlin"


# BL10-T2: Omitted string default

def test_bl10_t2_omitted_string_default():

    tool = FunctionTool.from_defaults(fn=get_weather)

    actual = tool.call().raw_output

    assert actual == "Berlin"


# BL10-T3: Explicit numeric defaults

def test_bl10_t3_explicit_numeric_defaults():

    tool = FunctionTool.from_defaults(fn=calculate)

    actual = tool.call(
        quantity=3,
        price=5,
    ).raw_output

    assert actual == 15


# BL10-T4: Omitted numeric defaults

def test_bl10_t4_omitted_numeric_defaults():

    tool = FunctionTool.from_defaults(fn=calculate)

    actual = tool.call().raw_output

    assert actual == 15


# BL10-T5: Explicit asynchronous default

@pytest.mark.asyncio
async def test_bl10_t5_explicit_async_default():

    tool = FunctionTool.from_defaults(
        async_fn=get_status
    )

    result = await tool.acall(status="ready")

    assert result.raw_output == "ready"


# BL10-T6: Omitted asynchronous default

@pytest.mark.asyncio
async def test_bl10_t6_omitted_async_default():

    tool = FunctionTool.from_defaults(
        async_fn=get_status
    )

    result = await tool.acall()

    assert result.raw_output == "ready"


# BL10-T7: Explicit default control

def test_bl10_t7_explicit_default_control():

    tool = FunctionTool.from_defaults(fn=get_weather)

    actual = tool.call(city="Berlin").raw_output

    assert actual == "Berlin"


# BL10-T8: Explicit override control

def test_bl10_t8_explicit_override_control():

    tool = FunctionTool.from_defaults(fn=get_weather)

    actual = tool.call(city="Montreal").raw_output

    assert actual == "Montreal"
