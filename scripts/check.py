"""Run the canonical project checks."""

import subprocess
import sys


def main() -> int:
    """Run lint, typing, tests, and transport integration checks."""
    commands = [
        [sys.executable, "-m", "ruff", "check", "."],
        [sys.executable, "-m", "ruff", "format", "--check", "."],
        [sys.executable, "-m", "mypy"],
        [sys.executable, "-m", "pytest"],
        [sys.executable, "scripts/test_server.py"],
    ]
    for command in commands:
        result = subprocess.run(command, check=False)  # noqa: S603 - commands are fixed above.
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
