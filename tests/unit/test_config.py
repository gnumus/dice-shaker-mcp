"""Tests for application settings."""

import pytest
from pydantic import ValidationError

from dice_shaker_mcp.config import Settings


def test_settings_unrelated_environment_key_is_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
    """Unknown prefixed environment keys do not break settings loading."""
    monkeypatch.setenv("DICE_SHAKER_UNUSED_TEST_KEY", "value")
    assert Settings().transport == "stdio"


def test_settings_invalid_log_level_raises_validation_error() -> None:
    """Unsupported log levels are rejected instead of silently falling back."""
    with pytest.raises(ValidationError):
        Settings(log_level="LOUD")
