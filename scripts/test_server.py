"""Exercise the installed server through stdio and HTTP transports, one tool at a time.

Layout:
    1. Settings of this script (constants, errors).
    2. Tool checks: one ``ToolCheck`` subclass per server tool, listed in ``CHECKS``.
    3. Transports: async context managers that yield an initialized ``ClientSession``.
    4. Orchestration: run every check over every transport.

To cover a new tool, add a ``ToolCheck`` subclass and append an instance to ``CHECKS``.
"""

import asyncio
import shutil
import socket
import subprocess
import sys
import time
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from pathlib import Path
from typing import ClassVar, Generic, NoReturn, TypeAlias, TypeVar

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

SessionFactory: TypeAlias = Callable[[str], AbstractAsyncContextManager[ClientSession]]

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
        structured = result.structuredContent
        if result.isError or not isinstance(structured, dict):
            _fail(f"{self.tool_name} failed over {transport}: {result}")
        output = self.parse(structured)
        sys.stdout.write(f"{transport}: {self.tool_name}: {self.describe(output)}\n")

    async def _check_rejection(
        self, session: ClientSession, transport: str, arguments: dict[str, object]
    ) -> None:
        result = await session.call_tool(self.tool_name, arguments)
        if not result.isError:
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
async def _stdio_session(command: str) -> AsyncIterator[ClientSession]:
    """Start the server over stdio and yield an initialized session."""
    parameters = StdioServerParameters(
        command=command, args=["--transport", "stdio"], cwd=str(PROJECT_ROOT)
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
async def _http_server(command: str) -> AsyncIterator[str]:
    """Run the server over HTTP and yield its MCP endpoint URL."""
    port = _available_port()
    process = subprocess.Popen(  # noqa: S603 - executes the installed project console script.
        [command, "--transport", "http", "--host", LOOPBACK_HOST, "--port", str(port)],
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
async def _http_session(command: str) -> AsyncIterator[ClientSession]:
    """Start the server over HTTP and yield an initialized session."""
    async with (
        _http_server(command) as url,
        streamable_http_client(url) as (read_stream, write_stream, _),
        ClientSession(read_stream, write_stream) as session,
    ):
        await session.initialize()
        yield session


TRANSPORTS: dict[str, SessionFactory] = {"stdio": _stdio_session, "http": _http_session}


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


async def _run(command: str) -> None:
    """Run every check over every transport."""
    for transport, open_session in TRANSPORTS.items():
        async with open_session(command) as session:
            await _verify_session(session, transport)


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
