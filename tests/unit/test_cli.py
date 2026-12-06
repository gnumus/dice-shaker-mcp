"""Tests for the command-line entry point."""

import sys
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from dice_shaker_mcp import cli
from dice_shaker_mcp.config import AuthConfig, Settings


def test_main_no_arguments_starts_stdio_transport(monkeypatch: pytest.MonkeyPatch) -> None:
    """The CLI starts the default stdio transport."""
    server = Mock()
    monkeypatch.setattr(cli, "create_server", lambda _settings: server)
    monkeypatch.setattr(cli, "load_auth_config", lambda _path: AuthConfig(enabled=False))
    monkeypatch.setattr(sys, "argv", ["dice-shaker-mcp"])

    cli.main()

    server.run.assert_called_once_with(transport="stdio")


def test_main_http_arguments_forwards_host_and_port(monkeypatch: pytest.MonkeyPatch) -> None:
    """The CLI forwards HTTP options to the server."""
    server = Mock()
    monkeypatch.setattr(cli, "create_server", lambda _settings: server)
    monkeypatch.setattr(cli, "load_auth_config", lambda _path: AuthConfig(enabled=False))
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
    monkeypatch.setattr(cli, "load_auth_config", lambda _path: AuthConfig(enabled=False))
    monkeypatch.setattr(sys, "argv", ["dice-shaker-mcp", "--log-level", "debug"])

    assert cli.parse_settings().log_level == "DEBUG"


def test_parse_settings_config_flag_overrides_default(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    """The short and long config flags select the YAML file."""
    config_path = tmp_path / "custom.yaml"
    monkeypatch.setattr(cli, "load_auth_config", lambda _path: AuthConfig(enabled=False))
    monkeypatch.setattr(sys, "argv", ["dice-shaker-mcp", "-c", str(config_path)])

    assert cli.parse_settings().config_path == config_path


def test_main_missing_config_exits_with_clear_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path
) -> None:
    """A missing configuration file produces a concise startup error."""
    config_path = tmp_path / "missing.yaml"
    monkeypatch.setattr(sys, "argv", ["dice-shaker-mcp", "--config", str(config_path)])

    with pytest.raises(SystemExit) as error:
        cli.main()

    assert error.value.code == 2
    assert f"Configuration file not found: {config_path}" in capsys.readouterr().err


def test_main_keyboard_interrupt_exits_without_traceback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A server interrupt exits with the conventional SIGINT status."""
    server = Mock()
    server.run.side_effect = KeyboardInterrupt
    settings = Settings(transport="http")
    monkeypatch.setattr(cli, "parse_settings", lambda: settings)
    monkeypatch.setattr(cli, "create_server", lambda _settings: server)

    with pytest.raises(SystemExit) as error:
        cli.main()

    assert error.value.code == 130
