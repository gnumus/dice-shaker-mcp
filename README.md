# Dice Shaker MCP

Dice Shaker MCP is a FastMCP server that provides a `get_random_int` tool for
generating integers in an inclusive range.

## Requirements

- Python 3.11 or newer
- pip

## Install

```bash
python -m pip install -e '.[dev]'
```

## Run

The server requires a YAML configuration file in the working directory named
`config.yaml` by default. Copy `config.yaml.sample` and edit its authentication
settings before starting the server:

```text
copy config.yaml.sample config.yaml
dice-shaker-mcp --transport stdio
```

For Streamable HTTP:

```text
dice-shaker-mcp --transport http --host 127.0.0.1 --port 8000
```

The HTTP MCP endpoint is `http://127.0.0.1:8000/mcp`. CLI options are
`--transport` (`stdio` or `http`), `--host`, `--port`, `--log-level`, and
`--config`. Environment-backed settings use the `DICE_SHAKER_` prefix.

## Tool

`get_random_int` accepts integer `min` and `max` bounds and returns an object
with the generated `value`. Both bounds are inclusive and must lie between 0
and 1,000,000 (fixed domain constants, not configurable); `min` must not exceed
`max`. For example, `{"min": 1, "max": 6}` generates a value suitable for a
six-sided die.

## Checks

Run the canonical quality and transport checks:

```text
python scripts/check.py
```

## Disclaimer

This software is provided **"as is"**, without warranty of any kind. Use it at your own risk—the author is not responsible for any damages, data loss, or other consequences resulting from its use.

See the [LICENSE](./LICENSE) file for full details.