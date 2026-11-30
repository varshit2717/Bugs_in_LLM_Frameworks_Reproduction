
"""
EV-05: LlamaIndex Default Argument Equivalence

Historical PR:
https://github.com/run-llama/llama_index/pull/20839

T1: String default equivalence
T2: Multiple parameter default equivalence
T3: Asynchronous default equivalence
T4: Explicit argument override control

No external LLM or API key required.
"""

import pytest

from pydantic import Field
from llama_index.core.tools import FunctionTool

# EV05-T1: String default equivalence

def test_ev05_t1_string_default_equivalence():

    def get_weather(
        city: str = Field(default="Berlin")
    ) -> str:
        return city

    tool = FunctionTool.from_defaults(fn=get_weather)

    source = tool.call(city="Berlin").raw_output
    followup = tool.call().raw_output

    assert source == "Berlin"

    assert followup == source, (
        "BUG: omitted Field default differs "
        "from the explicit default"
    )

# EV05-T2: Multiple parameter defaults

def test_ev05_t2_multiple_defaults():

    def calculate(
        quantity: int = Field(default=3),
        price: int = Field(default=5),
    ) -> int:
        return quantity * price

    tool = FunctionTool.from_defaults(fn=calculate)

    source = tool.call(
        quantity=3,
        price=5,
    ).raw_output

    followup = tool.call().raw_output

    assert source == 15
    assert followup == source

# EV05-T3: Async default equivalence

@pytest.mark.asyncio
async def test_ev05_t3_async_default_equivalence():

    async def get_status(
        status: str = Field(default="ready")
    ) -> str:
        return status

    tool = FunctionTool.from_defaults(
        async_fn=get_status
    )

    source_result = await tool.acall(
        status="ready"
    )

    followup_result = await tool.acall()

    assert source_result.raw_output == "ready"

    assert (
        followup_result.raw_output
        == source_result.raw_output
    ), "BUG: asynchronous Field default not resolved"

# EV05-T4: Explicit argument override control

def test_ev05_t4_explicit_override_control():

    def get_weather(
        city: str = Field(default="Berlin")
    ) -> str:
        return city

    tool = FunctionTool.from_defaults(fn=get_weather)

    source = tool.call(city="Berlin").raw_output

    followup = tool.call(city="Montreal").raw_output

    assert source == "Berlin"
    assert followup == "Montreal"
    assert source != followup
    