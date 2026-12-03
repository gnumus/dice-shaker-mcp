"""FastMCP adapter for the random integer generator."""

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from dice_shaker_mcp.errors import GeneratorError
from dice_shaker_mcp.logic.constants import RANDOM_INT
from dice_shaker_mcp.logic.generators.random_int import get_random_int as generate_random_int
from dice_shaker_mcp.models.dependencies import Dependencies
from dice_shaker_mcp.models.random_int import GetRandomIntOutput, MaxValue, MinValue

TOOL_DESCRIPTION = f"""Generate a random integer in an inclusive range.

Use this tool when you need an unbiased integer within specified bounds.
Returns an object with the generated integer as "value".
Both bounds must be between {RANDOM_INT.min_value:,} and {RANDOM_INT.max_value:,} (inclusive), \
and min must not be greater than max; otherwise the call fails with an error.
Example: {{"min": 1, "max": 6}}.
"""


def register_random_int_tool(mcp: FastMCP, deps: Dependencies) -> None:
    """Register the random integer tool with its runtime dependencies."""

    @mcp.tool(description=TOOL_DESCRIPTION)
    def get_random_int(min: MinValue, max: MaxValue) -> GetRandomIntOutput:
        try:
            return GetRandomIntOutput(value=generate_random_int(min, max, deps.rng))
        except GeneratorError as error:
            raise ToolError(str(error)) from error
