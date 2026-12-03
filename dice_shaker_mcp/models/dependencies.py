"""Dependencies shared with registered tools."""

import random
from dataclasses import dataclass

from dice_shaker_mcp.config import Settings


@dataclass(frozen=True)
class Dependencies:
    """Runtime dependencies passed explicitly to tool registrations."""

    settings: Settings
    rng: random.Random
