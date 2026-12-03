"""Tests for random integer generator logic."""

import random

import pytest
from pydantic import ValidationError

from dice_shaker_mcp.errors import InvalidParameterError, LimitExceededError
from dice_shaker_mcp.logic.constants import RANDOM_INT
from dice_shaker_mcp.logic.generators.random_int import get_random_int
from dice_shaker_mcp.models.random_int import GetRandomIntInput


def test_get_random_int_valid_range_returns_value_within_bounds() -> None:
    """Generated values stay within the inclusive requested range."""
    rng = random.Random(42)
    for _ in range(100):
        value = get_random_int(3, 5, rng)
        assert 3 <= value <= 5


def test_get_random_int_equal_bounds_returns_bound() -> None:
    """A single-value range returns its only valid value."""
    assert get_random_int(4, 4, random.Random()) == 4


def test_get_random_int_reversed_bounds_raises_invalid_parameter_error() -> None:
    """Reversed bounds are rejected with a domain-specific error."""
    with pytest.raises(InvalidParameterError, match="min must be less than or equal to max"):
        get_random_int(2, 1, random.Random())


def test_get_random_int_negative_minimum_raises_limit_exceeded_error() -> None:
    """A minimum below the fixed lower bound is rejected by the generator."""
    with pytest.raises(LimitExceededError, match="between 0 and 1000000"):
        get_random_int(-1, 5, random.Random())


def test_get_random_int_maximum_above_limit_raises_limit_exceeded_error() -> None:
    """A maximum above the fixed upper bound is rejected by the generator."""
    with pytest.raises(LimitExceededError, match="between 0 and 1000000"):
        get_random_int(0, RANDOM_INT.max_value + 1, random.Random())


def test_get_random_int_full_allowed_interval_returns_value_within_bounds() -> None:
    """The fixed interval itself is accepted at both boundaries."""
    value = get_random_int(RANDOM_INT.min_value, RANDOM_INT.max_value, random.Random(42))
    assert RANDOM_INT.min_value <= value <= RANDOM_INT.max_value


def test_get_random_int_input_bool_value_raises_validation_error() -> None:
    """Input fields reject values that Pydantic would otherwise coerce."""
    with pytest.raises(ValidationError):
        GetRandomIntInput(min=True, max=6)
