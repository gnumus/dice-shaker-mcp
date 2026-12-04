# Dice Shaker MCP

Dice Shaker MCP is a FastMCP server that provides a `get_random_int` tool for
generating integers in an inclusive range.

## Requirements

- Python 3.11 or newer
- pip

## Install

Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
```

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

## Run

The server uses stdio by default:

Linux:

```bash
dice-shaker-mcp
```

Windows (PowerShell):

```powershell
dice-shaker-mcp
```

For Streamable HTTP:

Linux:

```bash
dice-shaker-mcp --transport http --host 127.0.0.1 --port 8000
```

Windows (PowerShell):

```powershell
dice-shaker-mcp --transport http --host 127.0.0.1 --port 8000
```

The HTTP MCP endpoint is `http://127.0.0.1:8000/mcp`. CLI options are
`--transport` (`stdio` or `http`), `--host`, `--port`, and `--log-level`.
Environment-backed settings use the `DICE_SHAKER_` prefix.

## Tool

`get_random_int` accepts integer `min` and `max` bounds and returns an object
with the generated `value`. Both bounds are inclusive and must lie between 0
and 1,000,000 (fixed domain constants, not configurable); `min` must not exceed
`max`. For example, `{"min": 1, "max": 6}` generates a value suitable for a
six-sided die.

## Checks

Run the canonical quality and transport checks:

Linux:

```bash
python scripts/check.py
```

Windows (PowerShell):

```powershell
python scripts/check.py
```

## Disclaimer

This software is provided **"as is"**, without warranty of any kind. Use it at your own risk—the author is not responsible for any damages, data loss, or other consequences resulting from its use.

See the [LICENSE](./LICENSE) file for full details.