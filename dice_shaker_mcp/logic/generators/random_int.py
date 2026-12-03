"""Random integer generation logic."""

import random

from dice_shaker_mcp.errors import InvalidParameterError, LimitExceededError
from dice_shaker_mcp.logic.constants import RANDOM_INT


def _validate_bounds(minimum: int, maximum: int) -> None:
    """Raise a domain error unless the bounds are ordered and inside the allowed interval."""
    if minimum < RANDOM_INT.min_value or maximum > RANDOM_INT.max_value:
        raise LimitExceededError(RANDOM_INT.min_value, RANDOM_INT.max_value)
    if minimum > maximum:
        raise InvalidParameterError


def get_random_int(minimum: int, maximum: int, rng: random.Random) -> int:
    """Return an integer in the inclusive range [minimum, maximum]."""
    _validate_bounds(minimum, maximum)
    return rng.randint(minimum, maximum)
