"""Base classes for public Pydantic models."""

from pydantic import BaseModel, ConfigDict


class StrictModel(BaseModel):
    """A model that rejects unknown fields."""

    model_config = ConfigDict(extra="forbid")


class FrozenModel(StrictModel):
    """A strict model that cannot be changed after creation."""

    model_config = ConfigDict(extra="forbid", frozen=True)
