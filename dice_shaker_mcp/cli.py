"""Command-line entry point and logging configuration."""

import argparse
import logging
import sys
from pathlib import Path

from dice_shaker_mcp.config import ConfigurationError, Settings, load_auth_config
from dice_shaker_mcp.server import create_server


def parse_settings() -> Settings:
    """Parse command-line options over environment-backed defaults."""
    defaults = Settings()
    parser = argparse.ArgumentParser(description="Run the Dice Shaker MCP server.")
    parser.add_argument("--transport", choices=["stdio", "http"], default=defaults.transport)
    parser.add_argument("--host", default=defaults.host)
    parser.add_argument("--port", type=int, default=defaults.port)
    parser.add_argument("--log-level", type=str.upper, default=defaults.log_level)
    parser.add_argument("--config", "-c", type=Path, default=defaults.config_path)
    args = parser.parse_args()
    settings = Settings.model_validate(
        {
            **defaults.model_dump(),
            "config_path": args.config,
            "transport": args.transport,
            "host": args.host,
            "port": args.port,
            "log_level": args.log_level,
        }
    )
    return settings.model_copy(update={"auth": load_auth_config(settings.config_path)})


def main() -> None:
    """Start the server using the selected transport."""
    try:
        settings = parse_settings()
    except ConfigurationError as error:
        sys.stderr.write(f"Configuration error: {error}\n")
        raise SystemExit(2) from None
    logging.basicConfig(
        level=settings.log_level,
        stream=sys.stderr,
        format="%(levelname)s %(name)s: %(message)s",
    )
    server = create_server(settings)
    try:
        if settings.transport == "http":
            server.run(transport="http", host=settings.host, port=settings.port)
        else:
            server.run(transport="stdio")
    except KeyboardInterrupt:
        raise SystemExit(130) from None
