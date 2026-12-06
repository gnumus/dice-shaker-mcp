"""Tests for static API-key authentication."""

import asyncio
import logging

from dice_shaker_mcp.auth import ApiKeyVerifier, mask_api_key


def test_mask_api_key_keeps_only_last_five_characters() -> None:
    """Masking conceals a key except for its last five characters."""
    assert mask_api_key("long-secret-api-key") == "*****i-key"


def test_mask_api_key_short_key_does_not_reveal_key() -> None:
    """Masking does not expose keys of five characters or fewer."""
    assert mask_api_key("short") == "*****"


def test_api_key_verifier_accepts_configured_key() -> None:
    """Configured tokens return access information."""
    verifier = ApiKeyVerifier(["valid-key"], log_masked_keys=False)

    result = asyncio.run(verifier.verify_token("valid-key"))

    assert result is not None
    assert result.client_id == "dice-shaker-mcp"


def test_api_key_verifier_rejects_unconfigured_key() -> None:
    """Unconfigured tokens are rejected."""
    verifier = ApiKeyVerifier(["valid-key"], log_masked_keys=False)

    assert asyncio.run(verifier.verify_token("invalid-key")) is None


def test_api_key_verifier_logs_masked_key_only_when_enabled(caplog) -> None:
    """Authentication logs include masked tokens only when explicitly enabled."""
    verifier = ApiKeyVerifier(["long-secret-api-key"], log_masked_keys=True)

    with caplog.at_level(logging.INFO):
        asyncio.run(verifier.verify_token("long-secret-api-key"))
        asyncio.run(verifier.verify_token("wrong-secret-key"))

    assert "*****i-key" in caplog.text
    assert "*****t-key" in caplog.text
    assert "long-secret-api-key" not in caplog.text
    assert "wrong-secret-key" not in caplog.text


def test_api_key_verifier_never_logs_key_material_when_masking_is_disabled(caplog) -> None:
    """Authentication logs contain no token material when masking is disabled."""
    verifier = ApiKeyVerifier(["long-secret-api-key"], log_masked_keys=False)

    with caplog.at_level(logging.INFO):
        asyncio.run(verifier.verify_token("long-secret-api-key"))
        asyncio.run(verifier.verify_token("wrong-secret-key"))

    assert "Authentication accepted" in caplog.text
    assert "Authentication rejected" in caplog.text
    assert "long-secret-api-key" not in caplog.text
    assert "wrong-secret-key" not in caplog.text
