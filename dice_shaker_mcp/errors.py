"""Domain exceptions raised by generators."""


class GeneratorError(Exception):
    """Base class for generator errors."""


class InvalidParameterError(GeneratorError):
    """Raised when generator parameters are invalid."""

    def __init__(self) -> None:
        """Set the invalid-bound message."""
        super().__init__("min must be less than or equal to max")


class LimitExceededError(GeneratorError):
    """Raised when a value falls outside the fixed allowed interval."""

    def __init__(self, lowest: int, highest: int) -> None:
        """Set the message, naming the allowed interval."""
        super().__init__(f"min and max must be between {lowest} and {highest} (inclusive)")
