"""FastMCP server factory."""

import random
import secrets

from fastmcp import FastMCP

from dice_shaker_mcp.auth import ApiKeyVerifier
from dice_shaker_mcp.config import Settings
from dice_shaker_mcp.models.dependencies import Dependencies
from dice_shaker_mcp.tools.random_int import register_random_int_tool


def create_server(settings: Settings, rng: random.Random | None = None) -> FastMCP:
    """Create and configure the MCP server, defaulting to a secure random source."""
    deps = Dependencies(settings=settings, rng=rng if rng is not None else secrets.SystemRandom())
    auth = (
        ApiKeyVerifier(settings.auth.keys, settings.auth.log_masked_keys)
        if settings.auth.enabled
        else None
    )
    mcp = FastMCP("Dice Shaker MCP", auth=auth, mask_error_details=True)
    register_random_int_tool(mcp, deps)
    return mcp
