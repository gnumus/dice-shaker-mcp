"""Application settings."""

from pathlib import Path
from typing import Literal, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class ConfigurationError(ValueError):
    """Raised when the required YAML configuration is invalid or unreadable."""

    def __init__(self, path: Path, message: str) -> None:
        """Create a configuration error with its path and sanitized detail."""
        super().__init__(f"{message}: {path}")


class _MissingAuthKeysError(ValueError):
    """Report that enabled authentication has no usable keys."""

    def __init__(self) -> None:
        """Create a stable validation message without including key material."""
        super().__init__("auth.keys must contain at least one non-empty key when enabled")


class AuthConfig(BaseModel):
    """Configure static API-key authentication for HTTP requests."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool
    keys: list[str] = Field(default_factory=list)
    log_masked_keys: bool = False

    @model_validator(mode="after")
    def validate_enabled_keys(self) -> Self:
        """Require usable keys whenever authentication is enabled."""
        if self.enabled and (not self.keys or any(not key.strip() for key in self.keys)):
            raise _MissingAuthKeysError()
        return self


class _ConfigFile(BaseModel):
    """Validate the structure of the application YAML configuration."""

    model_config = ConfigDict(extra="forbid")

    auth: AuthConfig


def load_auth_config(config_path: Path) -> AuthConfig:
    """Load and validate authentication settings from the required YAML file."""
    path = config_path.expanduser()
    try:
        raw_config: object = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ConfigurationError(path, "Configuration file not found") from error
    except (OSError, UnicodeError) as error:
        raise ConfigurationError(path, "Unable to read configuration file") from error
    except yaml.YAMLError as error:
        raise ConfigurationError(path, "Unable to parse YAML configuration file") from error

    try:
        return _ConfigFile.model_validate(raw_config).auth
    except ValidationError as error:
        details = "; ".join(
            f"{'.'.join(str(part) for part in issue['loc'])}: {issue['msg']}"
            for issue in error.errors(include_input=False)
        )
        raise ConfigurationError(path, f"Invalid configuration file: {details}") from error


class Settings(BaseSettings):
    """Load runtime settings from the environment or defaults; ignore unknown keys."""

    model_config = SettingsConfigDict(env_prefix="DICE_SHAKER_", extra="ignore")

    config_path: Path = Path("config.yaml")
    auth: AuthConfig = Field(default_factory=lambda: AuthConfig(enabled=False))
    transport: Literal["stdio", "http"] = "stdio"
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=2000, le=65535)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
