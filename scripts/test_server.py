"""Exercise the installed server through stdio and HTTP transports, one tool at a time.

Layout:
    1. Settings of this script (constants, errors).
    2. Tool checks: one ``ToolCheck`` subclass per server tool, listed in ``CHECKS``.
    3. Transports: async context managers that yield an initialized ``ClientSession``.
    4. Orchestration: run every check over every transport.

To cover a new tool, add a ``ToolCheck`` subclass and append an instance to ``CHECKS``.
"""

import asyncio
import json
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from abc import ABC, abstractmethod
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import ClassVar, Generic, NoReturn, TypeVar

import httpx2 as httpx
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client

SERVER_COMMAND = "dice-shaker-mcp"
PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOOPBACK_HOST = "127.0.0.1"
HTTP_START_TIMEOUT_SECONDS = 15.0
HTTP_POLL_INTERVAL_SECONDS = 0.1
HTTP_CONNECT_TIMEOUT_SECONDS = 0.2
PROCESS_STOP_TIMEOUT_SECONDS = 5.0
HTTP_UNAUTHORIZED_STATUS = 401

OutputT = TypeVar("OutputT")


class CheckFailedError(Exception):
    """Raised when a server check does not behave as expected."""


def _fail(message: str) -> NoReturn:
    """Abort the run with a failed-check error."""
    raise CheckFailedError(message)


# ---------------------------------------------------------------------------
# Tool checks
# ---------------------------------------------------------------------------


class ToolCheck(ABC, Generic[OutputT]):
    """Knows how to call one tool, validate its result and describe it."""

    tool_name: ClassVar[str]

    @abstractmethod
    def arguments(self) -> dict[str, object]:
        """Return valid arguments for a successful call."""

    @abstractmethod
    def parse(self, structured: dict[str, object]) -> OutputT:
        """Validate the structured tool result and return it in a typed form."""

    @abstractmethod
    def describe(self, output: OutputT) -> str:
        """Return the text printed for a successful result (includes generated values)."""

    def rejected_arguments(self) -> list[dict[str, object]]:
        """Return argument sets the tool must reject with an error result."""
        return []

    async def run(self, session: ClientSession, transport: str, listed: set[str]) -> None:
        """Check registration, a successful call, and every rejected call."""
        if self.tool_name not in listed:
            _fail(f"{self.tool_name} missing from {transport} server")
        await self._check_success(session, transport)
        for arguments in self.rejected_arguments():
            await self._check_rejection(session, transport, arguments)

    async def _check_success(self, session: ClientSession, transport: str) -> None:
        result = await session.call_tool(self.tool_name, self.arguments())
        structured = result.structured_content
        if result.is_error or not isinstance(structured, dict):
            _fail(f"{self.tool_name} failed over {transport}: {result}")
        output = self.parse(structured)
        sys.stdout.write(f"{transport}: {self.tool_name}: {self.describe(output)}\n")

    async def _check_rejection(
        self, session: ClientSession, transport: str, arguments: dict[str, object]
    ) -> None:
        result = await session.call_tool(self.tool_name, arguments)
        if not result.is_error:
            _fail(f"{self.tool_name} accepted invalid arguments {arguments} over {transport}")


class RandomIntCheck(ToolCheck[int]):
    """Check for the ``get_random_int`` tool."""

    tool_name = "get_random_int"
    low = 1
    high = 42

    def arguments(self) -> dict[str, object]:
        """Return a valid inclusive range."""
        return {"min": self.low, "max": self.high}

    def parse(self, structured: dict[str, object]) -> int:
        """Return the generated integer, which must lie in the requested range."""
        value = structured.get("value")
        if (
            not isinstance(value, int)
            or isinstance(value, bool)
            or not self.low <= value <= self.high
        ):
            _fail(f"Unexpected get_random_int result: {structured}")
        return value

    def describe(self, output: int) -> str:
        """Print the generated value."""
        return str(output)

    def rejected_arguments(self) -> list[dict[str, object]]:
        """Return a negative minimum and reversed bounds."""
        return [{"min": -1, "max": 5}, {"min": 6, "max": 1}]


CHECKS: tuple[ToolCheck[int], ...] = (RandomIntCheck(),)


# ---------------------------------------------------------------------------
# Transports
# ---------------------------------------------------------------------------


def _server_executable() -> str:
    """Find the installed console-script executable."""
    executable = shutil.which(SERVER_COMMAND)
    if executable:
        return executable
    candidate = Path(sys.executable).parent / f"{SERVER_COMMAND}.exe"
    if candidate.is_file():
        return str(candidate)
    _fail(f"Could not find installed console script: {SERVER_COMMAND}")


@asynccontextmanager
async def _stdio_session(command: str, config_path: Path) -> AsyncGenerator[ClientSession, None]:
    """Start the server over stdio and yield an initialized session."""
    parameters = StdioServerParameters(
        command=command,
        args=["--transport", "stdio", "--config", str(config_path)],
        cwd=str(PROJECT_ROOT),
    )
    async with (
        stdio_client(parameters) as (read_stream, write_stream),
        ClientSession(read_stream, write_stream) as session,
    ):
        await session.initialize()
        yield session


def _available_port() -> int:
    """Reserve an available TCP port for the HTTP server."""
    with socket.socket() as sock:
        sock.bind((LOOPBACK_HOST, 0))
        return int(sock.getsockname()[1])


async def _wait_for_http(port: int, process: subprocess.Popen[bytes]) -> None:
    """Wait for the HTTP endpoint to accept connections."""
    deadline = time.monotonic() + HTTP_START_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if process.poll() is not None:
            _fail(f"HTTP server exited with status {process.returncode}")
        try:
            with socket.create_connection(
                (LOOPBACK_HOST, port), timeout=HTTP_CONNECT_TIMEOUT_SECONDS
            ):
                return
        except OSError:
            await asyncio.sleep(HTTP_POLL_INTERVAL_SECONDS)
    _fail(f"HTTP server did not start within {HTTP_START_TIMEOUT_SECONDS} s")


def _stop_process(process: subprocess.Popen[bytes]) -> None:
    """Terminate the server process, killing it if it does not stop in time."""
    process.terminate()
    try:
        process.wait(timeout=PROCESS_STOP_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


@asynccontextmanager
async def _http_server(command: str, config_path: Path) -> AsyncGenerator[str, None]:
    """Run the server over HTTP and yield its MCP endpoint URL."""
    port = _available_port()
    process = subprocess.Popen(  # noqa: S603 - executes the installed project console script.
        [
            command,
            "--transport",
            "http",
            "--host",
            LOOPBACK_HOST,
            "--port",
            str(port),
            "--config",
            str(config_path),
        ],
        cwd=PROJECT_ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        await _wait_for_http(port, process)
        yield f"http://{LOOPBACK_HOST}:{port}/mcp"
    finally:
        _stop_process(process)


@asynccontextmanager
async def _http_session(
    url: str, api_key: str | None = None
) -> AsyncGenerator[ClientSession, None]:
    """Connect to an HTTP server and yield an initialized session."""
    headers = {"Authorization": f"Bearer {api_key}"} if api_key is not None else {}
    async with (
        httpx.AsyncClient(headers=headers) as http_client,
        streamable_http_client(url, http_client=http_client) as (
            read_stream,
            write_stream,
        ),
        ClientSession(read_stream, write_stream) as session,
    ):
        await session.initialize()
        yield session


async def _assert_http_request_rejected(url: str, api_key: str | None) -> None:
    """Require HTTP requests with missing or incorrect keys to return unauthorized."""
    headers = {"Authorization": f"Bearer {api_key}"} if api_key is not None else {}
    async with httpx.AsyncClient() as client:
        response = await client.get(url, headers=headers)
    if response.status_code != HTTP_UNAUTHORIZED_STATUS:
        _fail(f"HTTP request with {api_key or 'no key'} was not rejected: {response.status_code}")


def _write_config(directory: Path, enabled: bool, keys: list[str]) -> Path:
    """Write a temporary YAML configuration as JSON-compatible YAML."""
    path = directory / f"config-{enabled}.yaml"
    config = {"auth": {"enabled": enabled, "keys": keys}}
    path.write_text(json.dumps(config), encoding="utf-8")
    return path


async def _run_stdio(command: str, config_path: Path) -> None:
    """Check that stdio works regardless of HTTP authentication settings."""
    async with _stdio_session(command, config_path) as session:
        await _verify_session(session, "stdio")


async def _run_http_without_auth(command: str, config_path: Path) -> None:
    """Check that HTTP works without a key when authentication is disabled."""
    async with _http_server(command, config_path) as url, _http_session(url) as session:
        await _verify_session(session, "http (authentication disabled)")


async def _run_http_with_auth(command: str, config_path: Path, api_key: str) -> None:
    """Check key acceptance and rejection when HTTP authentication is enabled."""
    async with _http_server(command, config_path) as url:
        await _assert_http_request_rejected(url, None)
        await _assert_http_request_rejected(url, "invalid-test-key")
        async with _http_session(url, api_key) as session:
            await _verify_session(session, "http (authenticated)")


async def _run(command: str) -> None:
    """Run stdio and both HTTP authentication scenarios with temporary configs."""
    with tempfile.TemporaryDirectory() as temporary_directory:
        directory = Path(temporary_directory)
        api_key = secrets.token_urlsafe(32)
        disabled_config = _write_config(directory, False, [])
        enabled_config = _write_config(directory, True, [api_key])
        await _run_stdio(command, enabled_config)
        await _run_http_without_auth(command, disabled_config)
        await _run_http_with_auth(command, enabled_config, api_key)


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------


async def _verify_session(session: ClientSession, transport: str) -> None:
    """Require a check for every listed tool, then run all checks."""
    listed = {tool.name for tool in (await session.list_tools()).tools}
    unchecked = listed - {check.tool_name for check in CHECKS}
    if unchecked:
        _fail(f"No check registered for tools: {sorted(unchecked)}")
    for check in CHECKS:
        await check.run(session, transport, listed)


async def main() -> int:
    """Verify all tools over all supported transports and return the exit code."""
    try:
        await _run(_server_executable())
    except CheckFailedError as error:
        sys.stderr.write(f"{error}\n")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
