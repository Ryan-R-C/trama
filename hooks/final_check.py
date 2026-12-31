#!/usr/bin/env python3
"""Hook: final_check - Stop (RN-705).

At the end of a turn with changes, runs the check. If it fails, shows the last
``STOP_OUTPUT_LINES`` lines and keeps the turn going. After
``MAX_STOP_RETRIES`` consecutive failures in a session, the next failure lets
the turn end with a warning that a human is needed.

Two modes:

- Scaffold: ``<root>/<[app] path>`` is the top of its own git repository.
  Changes are looked for there, and ``[app] check_command`` runs there.
- Base repository (no app): changes at the root run ``make check`` (owner
  decision, 31/12).

DEFAULT (to review): ``check_command`` runs without a shell, so a composite
command needs a script or a make target.
DEFAULT (to review): without ``check_command`` the hook warns and does not
block; there is no fallback to ``make check`` (RN-803).
DEFAULT (to review): on Python 3.10, which has no ``tomllib``, a project with
``.trama/config.toml`` gets a warning and no check, so no turn is blocked.
DEFAULT (to review): if the failure counter in ``.trama/tmp/`` cannot be kept,
the hook shows the failure and warns without blocking, so it cannot block every
turn forever.

Only standard library (RN-701).

Input: JSON via stdin (session_id, cwd).
Output: exit 0 (let the turn end), 2 (keep going, instruction in stderr).
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any

from _project import project_root

# The same defaults as spec section 13.
DEFAULT_PARAMS = {"MAX_STOP_RETRIES": 3, "STOP_OUTPUT_LINES": 40}
CHECK_TIMEOUT_S = 300
GIT_LOCATION_VARS = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR")


class ConfigError(Exception):
    """.trama/config.toml cannot be read or has a value of the wrong type."""


class NoTomlReader(Exception):
    """This Python has no tomllib (3.10), so the config cannot be read."""


def load_config(root: Path) -> tuple[dict[str, int], str, str]:
    """``(params, app path, check command)`` from ``.trama/config.toml``."""
    config = root / ".trama" / "config.toml"
    params = dict(DEFAULT_PARAMS)
    try:
        text = config.read_text(encoding="utf-8")
    except FileNotFoundError:
        return params, "app", ""
    except (OSError, UnicodeDecodeError) as exc:
        raise ConfigError(f"{config}: cannot read config: {exc}") from exc
    try:
        import tomllib  # Python 3.11+
    except ImportError as exc:
        raise NoTomlReader(str(exc)) from exc
    try:
        data = tomllib.loads(text)
    except ValueError as exc:
        raise ConfigError(f"{config}: cannot read config: {exc}") from exc

    def table(name: str) -> dict[str, Any]:
        value = data.get(name, {})
        if not isinstance(value, dict):
            raise ConfigError(f"{config}: [{name}] must be a table")
        return value

    for key, number in DEFAULT_PARAMS.items():
        value = table("params").get(key, number)
        if type(value) is not int:  # a TOML boolean is not an integer
            raise ConfigError(f"{config}: [params] {key} must be an integer")
        params[key] = value

    app = table("app")
    values = []
    for key, default in (("path", "app"), ("check_command", "")):
        value = app.get(key, default)
        if not isinstance(value, str):
            raise ConfigError(f"{config}: [app] {key} must be a string")
        values.append(value)
    return params, values[0], values[1]


def counter_file(session_id: str, root: Path) -> Path:
    tmp_dir = root / ".trama" / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    safe_id = "".join(c if c.isalnum() or c in "-_" else "_" for c in session_id)
    return tmp_dir / f"final_check_{safe_id}.txt"


def read_failures(session_id: str, root: Path) -> int:
    try:
        return int(counter_file(session_id, root).read_text().strip())
    except (OSError, ValueError):
        return 0


def write_failures(session_id: str, count: int, root: Path) -> bool:
    """Whether the counter could be written."""
    try:
        counter_file(session_id, root).write_text(str(count))
    except OSError:
        return False
    return True


def git_env() -> dict[str, str]:
    """The environment without what would point git at another repository."""
    return {k: v for k, v in os.environ.items() if k not in GIT_LOCATION_VARS}


def is_own_repository(folder: Path) -> bool:
    """Whether ``folder`` is the top of its own git repository."""
    if not folder.is_dir():
        return False
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=folder,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
            env=git_env(),
        )
        return (
            result.returncode == 0
            and Path(result.stdout.rstrip("\n")).resolve() == folder.resolve()
        )
    except (subprocess.SubprocessError, OSError):
        return False


def has_changes(folder: Path, env: dict[str, str] | None = None) -> bool:
    """Uncommitted changes, untracked files included."""
    try:
        result = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=normal"],
            cwd=folder,
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
            env=env,
        )
        return result.returncode != 0 or bool(result.stdout.strip())
    except (subprocess.SubprocessError, OSError, ValueError):
        return True  # cannot tell: run the check


def run_check(
    command: list[str], folder: Path, env: dict[str, str] | None = None
) -> tuple[int, str]:
    """``(exit code, output)``; a timeout or a command that cannot run fails."""
    try:
        result = subprocess.run(
            command,
            check=False,
            cwd=folder,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,  # one stream, so the tail keeps the order
            text=True,
            errors="replace",
            timeout=CHECK_TIMEOUT_S,
            env=env,
        )
    except subprocess.TimeoutExpired:
        return -1, f"Timeout: the check took more than {CHECK_TIMEOUT_S} seconds"
    except (OSError, ValueError) as exc:
        return -1, f"Cannot run the check: {exc}"
    return result.returncode, result.stdout


def warn(message: str) -> None:
    """Warn on a turn that ends: stderr is not shown then, systemMessage is."""
    print(message, file=sys.stderr)
    print(json.dumps({"systemMessage": message}))


def fail(
    session_id: str, root: Path, name: str, output: str, params: dict[str, int]
) -> int:
    """Count the failure and return the hook's exit code (RN-705)."""
    retries = params["MAX_STOP_RETRIES"]
    attempt = read_failures(session_id, root) + 1
    kept = write_failures(session_id, attempt, root)

    count = params["STOP_OUTPUT_LINES"]
    lines = output.strip().splitlines()[-count:] if count > 0 else []
    print(f"❌ Stop check: '{name}' failed.", file=sys.stderr)
    print(f"   attempt {attempt}/{retries}", file=sys.stderr)
    print("   --- Last lines of the output ---", file=sys.stderr)
    for line in lines:
        print(f"   {line}", file=sys.stderr)
    print("   --------------------------------", file=sys.stderr)

    if not kept:
        warn(
            f"⚠️  Stop check: '{name}' failed, and the failure count cannot be "
            f"kept in {root / '.trama' / 'tmp'}; fix that folder (.trama/tmp)."
        )
        return 0
    if attempt <= retries:
        return 2
    write_failures(session_id, 0, root)
    warn(f"⚠️  Stop check: '{name}' still fails after {retries} retries; I need you.")
    return 0


def check(session_id: str, root: Path) -> int:
    try:
        params, app_path, check_command = load_config(root)
    except NoTomlReader:
        warn(
            "⚠️  Stop check: nothing was checked. Reading .trama/config.toml "
            "needs Python 3.11 or later."
        )
        return 0
    except ConfigError as exc:
        return fail(
            session_id, root, "read .trama/config.toml", str(exc), DEFAULT_PARAMS
        )

    app = root / app_path
    scaffold = is_own_repository(app)
    folder = app if scaffold else root
    env = git_env() if scaffold else None

    if not has_changes(folder, env):
        write_failures(session_id, 0, root)
        return 0

    if scaffold:
        name = check_command
        try:
            command = shlex.split(check_command)
        except ValueError as exc:
            output = f"Invalid [app] check_command in .trama/config.toml: {exc}"
            return fail(session_id, root, name, output, params)
        if not command:
            warn(
                "⚠️  Stop check: nothing was checked. "
                "Set [app] check_command in .trama/config.toml (RN-803)."
            )
            return 0
    else:
        command = ["make", "check"]
        name = "make check"

    code, output = run_check(command, folder, env)
    if code == 0:
        write_failures(session_id, 0, root)
        return 0
    return fail(session_id, root, name, output, params)


def main() -> None:
    try:
        input_data = json.load(sys.stdin)
    except json.JSONDecodeError:
        sys.exit(0)  # invalid input: do not block

    session_id = input_data.get("session_id", "")
    root = project_root(input_data)
    if root is None:
        sys.exit(0)  # not a Trama project: the plugin stays out of the way
    if not session_id:
        sys.exit(0)
    sys.exit(check(session_id, root))


if __name__ == "__main__":
    main()
