"""Common test fixtures."""

import random

import pytest

from dice_shaker_mcp.config import Settings
from dice_shaker_mcp.models.dependencies import Dependencies


@pytest.fixture
def settings() -> Settings:
    """Provide deterministic settings for tests."""
    return Settings()


@pytest.fixture
def dependencies(settings: Settings) -> Dependencies:
    """Provide dependencies with a seeded random generator."""
    return Dependencies(settings=settings, rng=random.Random(42))
