"""Tests for the command-line entry point."""

import sys
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from dice_shaker_mcp import cli


def test_main_no_arguments_starts_stdio_transport(monkeypatch: pytest.MonkeyPatch) -> None:
    """The CLI starts the default stdio transport."""
    server = Mock()
    monkeypatch.setattr(cli, "create_server", lambda _settings: server)
    monkeypatch.setattr(sys, "argv", ["dice-shaker-mcp"])

    cli.main()

    server.run.assert_called_once_with(transport="stdio")


def test_main_http_arguments_forwards_host_and_port(monkeypatch: pytest.MonkeyPatch) -> None:
    """The CLI forwards HTTP options to the server."""
    server = Mock()
    monkeypatch.setattr(cli, "create_server", lambda _settings: server)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "dice-shaker-mcp",
            "--transport",
            "http",
            "--host",
            "localhost",
            "--port",
            "9000",
            "--log-level",
            "DEBUG",
        ],
    )

    cli.main()

    server.run.assert_called_once_with(transport="http", host="localhost", port=9000)


def test_parse_settings_out_of_range_port_raises_validation_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CLI-provided settings are validated before server startup."""
    monkeypatch.setattr(sys, "argv", ["dice-shaker-mcp", "--port", "70000"])

    with pytest.raises(ValidationError):
        cli.parse_settings()


def test_parse_settings_lowercase_log_level_is_normalized(monkeypatch: pytest.MonkeyPatch) -> None:
    """Log levels are accepted case-insensitively."""
    monkeypatch.setattr(sys, "argv", ["dice-shaker-mcp", "--log-level", "debug"])

    assert cli.parse_settings().log_level == "DEBUG"
