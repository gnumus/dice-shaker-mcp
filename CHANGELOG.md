# Changelog

## 0.2.0

- Require YAML configuration at startup and support `--config` / `-c` to select
  the file. HTTP supports optional static Bearer-key authentication; stdio remains
  unauthenticated. Masked authentication logging is opt-in.

## 0.1.0

- Add the `get_random_int` MCP tool with inclusive bounds and a configurable
  maximum range.
- Add stdio and Streamable HTTP server startup and transport integration checks.
- Define the initial tool input schema snapshot (unchanged by review fixes).
- Tool description documents the range limit and error cases; the limit error names the
  configured limit. `--log-level` and `DICE_SHAKER_LOG_LEVEL` accept only standard level names.
