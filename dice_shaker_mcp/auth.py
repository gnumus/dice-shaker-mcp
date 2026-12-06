"""HTTP API-key authentication."""

import logging

from fastmcp.server.auth import TokenVerifier
from fastmcp.server.auth.auth import AccessToken

logger = logging.getLogger(__name__)

MASKED_KEY_PREFIX = "*****"
VISIBLE_KEY_SUFFIX_LENGTH = 5


def mask_api_key(key: str) -> str:
    """Mask a key while retaining its last five characters when possible."""
    if len(key) <= VISIBLE_KEY_SUFFIX_LENGTH:
        return MASKED_KEY_PREFIX
    return f"{MASKED_KEY_PREFIX}{key[-VISIBLE_KEY_SUFFIX_LENGTH:]}"


class ApiKeyVerifier(TokenVerifier):
    """Verify static API keys and optionally log only their masked forms."""

    def __init__(self, keys: list[str], log_masked_keys: bool) -> None:
        """Initialize the verifier with configured keys and logging policy."""
        super().__init__()
        self._keys = frozenset(keys)
        self._log_masked_keys = log_masked_keys

    async def verify_token(self, token: str) -> AccessToken | None:
        """Return access information for a configured key, or reject it."""
        if token not in self._keys:
            self._log_authentication("rejected", token)
            return None
        self._log_authentication("accepted", token)
        return AccessToken(token=token, client_id="dice-shaker-mcp", scopes=[])

    def _log_authentication(self, result: str, token: str) -> None:
        """Log an authentication result without exposing the full API key."""
        if self._log_masked_keys:
            logger.info("Authentication %s for API key %s", result, mask_api_key(token))
        else:
            logger.info("Authentication %s", result)
