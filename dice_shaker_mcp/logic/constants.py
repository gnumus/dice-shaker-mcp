"""Fixed domain constants, grouped by topic."""

from dataclasses import dataclass
from typing import Final


@dataclass(frozen=True)
class RandomIntConstants:
    """Fixed inclusive bounds for the random integer generator."""

    min_value: int
    max_value: int


RANDOM_INT: Final = RandomIntConstants(min_value=0, max_value=1_000_000)
