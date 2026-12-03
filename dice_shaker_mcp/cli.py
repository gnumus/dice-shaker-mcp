"""Command-line entry point and logging configuration."""

import argparse
import logging
import sys

from dice_shaker_mcp.config import Settings
from dice_shaker_mcp.server import create_server


def parse_settings() -> Settings:
    """Parse command-line options over environment-backed defaults."""
    defaults = Settings()
    parser = argparse.ArgumentParser(description="Run the Dice Shaker MCP server.")
    parser.add_argument("--transport", choices=["stdio", "http"], default=defaults.transport)
    parser.add_argument("--host", default=defaults.host)
    parser.add_argument("--port", type=int, default=defaults.port)
    parser.add_argument("--log-level", type=str.upper, default=defaults.log_level)
    args = parser.parse_args()
    return Settings.model_validate(
        {
            **defaults.model_dump(),
            "transport": args.transport,
            "host": args.host,
            "port": args.port,
            "log_level": args.log_level,
        }
    )


def main() -> None:
    """Start the server using the selected transport."""
    settings = parse_settings()
    logging.basicConfig(
        level=settings.log_level,
        stream=sys.stderr,
        format="%(levelname)s %(name)s: %(message)s",
    )
    server = create_server(settings)
    if settings.transport == "http":
        server.run(transport="http", host=settings.host, port=settings.port)
    else:
        server.run(transport="stdio")
