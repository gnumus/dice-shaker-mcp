"""Tests for application settings."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from dice_shaker_mcp.config import AuthConfig, ConfigurationError, Settings, load_auth_config


def test_settings_unrelated_environment_key_is_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
    """Unknown prefixed environment keys do not break settings loading."""
    monkeypatch.setenv("DICE_SHAKER_UNUSED_TEST_KEY", "value")
    assert Settings().transport == "stdio"


def test_settings_invalid_log_level_raises_validation_error() -> None:
    """Unsupported log levels are rejected instead of silently falling back."""
    with pytest.raises(ValidationError):
        Settings(log_level="LOUD")


def test_load_auth_config_reads_valid_configuration(tmp_path: Path) -> None:
    """A valid configuration file supplies authentication settings."""
    config_path = tmp_path / "config.yaml"
    config_path.write_text(
        "auth:\n  enabled: true\n  keys:\n    - secret-api-key\n  log_masked_keys: true\n",
        encoding="utf-8",
    )

    auth = load_auth_config(config_path)

    assert auth == AuthConfig(enabled=True, keys=["secret-api-key"], log_masked_keys=True)


def test_load_auth_config_missing_file_raises_clear_error(tmp_path: Path) -> None:
    """A missing configuration file fails with its path in the error."""
    config_path = tmp_path / "missing.yaml"

    with pytest.raises(ConfigurationError, match="Configuration file not found"):
        load_auth_config(config_path)


@pytest.mark.parametrize(
    "keys",
    ["", "  ", "[]"],
)
def test_load_auth_config_enabled_without_keys_raises_clear_error(
    tmp_path: Path, keys: str
) -> None:
    """Enabled authentication rejects missing, empty, and blank keys."""
    config_path = tmp_path / "config.yaml"
    config_path.write_text(f"auth:\n  enabled: true\n  keys: {keys}\n", encoding="utf-8")

    with pytest.raises(ConfigurationError, match=r"auth\.keys"):
        load_auth_config(config_path)


def test_load_auth_config_malformed_yaml_raises_clear_error(tmp_path: Path) -> None:
    """Malformed YAML fails without echoing configuration contents."""
    config_path = tmp_path / "config.yaml"
    config_path.write_text("auth: [", encoding="utf-8")

    with pytest.raises(ConfigurationError, match="Unable to parse YAML"):
        load_auth_config(config_path)
