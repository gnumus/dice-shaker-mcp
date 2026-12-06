"""Integration tests for HTTP API-key authentication."""

import asyncio

import httpx2 as httpx
from fastmcp import FastMCP

from dice_shaker_mcp.config import AuthConfig, Settings
from dice_shaker_mcp.server import create_server

INITIALIZE_REQUEST = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2025-03-26",
        "capabilities": {},
        "clientInfo": {"name": "auth-test", "version": "1.0"},
    },
}


async def _send_initialize(server: FastMCP, headers: dict[str, str] | None = None) -> int:
    """Send an MCP initialization request and return its HTTP status."""
    app = server.http_app()
    request_headers = {"Accept": "application/json, text/event-stream", **(headers or {})}
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://testserver"
        ) as client,
    ):
        response = await client.post("/mcp", json=INITIALIZE_REQUEST, headers=request_headers)
    return response.status_code


def _initialize(server: FastMCP, headers: dict[str, str] | None = None) -> int:
    """Run an MCP initialization request against the in-process HTTP app."""
    return asyncio.run(_send_initialize(server, headers))


def test_http_auth_enabled_accepts_configured_key() -> None:
    """HTTP initialization succeeds with a configured Bearer token."""
    settings = Settings(auth=AuthConfig(enabled=True, keys=["valid-key"]))

    status_code = _initialize(create_server(settings), {"Authorization": "Bearer valid-key"})

    assert status_code == 200


def test_http_auth_enabled_rejects_missing_key() -> None:
    """HTTP initialization is rejected when no Bearer token is provided."""
    settings = Settings(auth=AuthConfig(enabled=True, keys=["valid-key"]))

    assert _initialize(create_server(settings)) == 401


def test_http_auth_enabled_rejects_wrong_key() -> None:
    """HTTP initialization is rejected when the Bearer token is unknown."""
    settings = Settings(auth=AuthConfig(enabled=True, keys=["valid-key"]))

    status_code = _initialize(create_server(settings), {"Authorization": "Bearer wrong-key"})

    assert status_code == 401


def test_http_auth_disabled_accepts_request_without_key() -> None:
    """HTTP initialization succeeds without a key when authentication is disabled."""
    settings = Settings(auth=AuthConfig(enabled=False))

    assert _initialize(create_server(settings)) == 200
