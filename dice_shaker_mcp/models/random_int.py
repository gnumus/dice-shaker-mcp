"""Models for the random integer generator."""

from typing import Annotated

from pydantic import Field

from dice_shaker_mcp.models.base import FrozenModel, StrictModel

MinValue = Annotated[
    int, Field(strict=True, description="The smallest integer that may be returned.")
]
MaxValue = Annotated[
    int, Field(strict=True, description="The largest integer that may be returned.")
]


class GetRandomIntInput(StrictModel):
    """Input parameters for generating a random integer."""

    min: MinValue
    max: MaxValue


class GetRandomIntOutput(FrozenModel):
    """The result of generating a random integer."""

    value: int
