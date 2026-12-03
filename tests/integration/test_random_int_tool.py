"""Integration tests for the random integer MCP tool."""

import asyncio
import json
import random
from pathlib import Path

import pytest
from fastmcp import Client
from fastmcp.client.client import CallToolResult
from fastmcp.client.tasks import ToolTask
from fastmcp.exceptions import ToolError
from mcp.types import Tool

from dice_shaker_mcp.models.dependencies import Dependencies
from dice_shaker_mcp.server import create_server

SNAPSHOT = Path(__file__).parents[1] / "snapshots" / "get_random_int.json"


async def _list_tools(dependencies: Dependencies) -> list[Tool]:
    server = create_server(dependencies.settings, dependencies.rng)
    async with Client(server) as client:
        return await client.list_tools()


async def _call_tool(dependencies: Dependencies, minimum: int, maximum: int) -> CallToolResult:
    server = create_server(dependencies.settings, dependencies.rng)
    async with Client(server) as client:
        result = await client.call_tool(
            "get_random_int", {"min": minimum, "max": maximum}, task=False
        )
    assert not isinstance(result, ToolTask)
    return result


def test_get_random_int_valid_range_returns_value_within_bounds(
    dependencies: Dependencies,
) -> None:
    """The in-memory MCP tool returns a value within the inclusive range."""
    result = asyncio.run(_call_tool(dependencies, 1, 6))
    assert result.data is not None
    assert 1 <= result.data.value <= 6


def test_get_random_int_injected_rng_is_used_by_tool(dependencies: Dependencies) -> None:
    """The tool draws from the injected random source, so seeded runs are repeatable."""
    result = asyncio.run(_call_tool(dependencies, 1, 6))
    assert result.data is not None
    assert result.data.value == random.Random(42).randint(1, 6)  # noqa: S311 - seeded test PRNG.


def test_get_random_int_reversed_range_raises_tool_error(dependencies: Dependencies) -> None:
    """Domain errors are returned as tool errors."""
    with pytest.raises(ToolError, match="min must be less than or equal to max"):
        asyncio.run(_call_tool(dependencies, 8, 2))


def test_get_random_int_maximum_above_limit_raises_error_naming_interval(
    dependencies: Dependencies,
) -> None:
    """A maximum above the fixed upper bound is rejected with the interval in the message."""
    with pytest.raises(ToolError, match="between 0 and 1000000"):
        asyncio.run(_call_tool(dependencies, 1, 1_000_001))


def test_get_random_int_negative_minimum_raises_error_naming_interval(
    dependencies: Dependencies,
) -> None:
    """A negative minimum is rejected with the interval in the message."""
    with pytest.raises(ToolError, match="between 0 and 1000000"):
        asyncio.run(_call_tool(dependencies, -1, 5))


def test_get_random_int_schema_matches_snapshot(dependencies: Dependencies) -> None:
    """The published input schema remains consciously versioned."""
    tools = asyncio.run(_list_tools(dependencies))
    tool = next(tool for tool in tools if tool.name == "get_random_int")
    assert tool.inputSchema == json.loads(SNAPSHOT.read_text(encoding="utf-8"))
