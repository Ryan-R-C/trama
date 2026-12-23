"""Spec section 13: parameters with defaults, overridable per scaffold.

Each scaffold may change a parameter in the ``[params]`` section of
``.trama/config.toml``; the CLI uses the default from the table when the
parameter is not there. A config that can't be read or doesn't match the
table fails closed (RN-706).
"""

from __future__ import annotations

import tomllib
from pathlib import Path

CONFIG_PATH = Path(".trama") / "config.toml"

DEFAULTS: dict[str, object] = {
    "MAX_QUESTIONS_PER_BLOCK": 4,
    "MAX_FILES_PER_TASK": 5,
    "HOOK_TIMEOUT_MS": 200,
    "MAX_STOP_RETRIES": 3,
    "STOP_OUTPUT_LINES": 40,
    "CI_WARN_DAYS": 7,
    "MAX_TURNS_PLAN": 40,
    "MAX_TURNS_IMPLEMENT": 60,
    "JOB_TIMEOUT_MIN": 45,
    "DOCS_LANGUAGE": "pt-BR",
    "PILOT_GREEN_TARGET": 0.70,
    "BENCHMARK_RUNS": 3,
}


class ParamsError(ValueError):
    """The [params] section of .trama/config.toml is invalid."""


def _coerce(config: Path, key: str, value: object) -> object:
    """Value with the default's exact type; an int is accepted for a float.

    ``type(...) is`` rather than ``isinstance`` so that a TOML boolean
    is not taken for an integer.
    """
    expected = type(DEFAULTS[key])
    if expected is float and type(value) is int:
        return float(value)
    if type(value) is not expected:
        raise ParamsError(
            f"{config}: [params] {key} must be {expected.__name__}, "
            f"got {type(value).__name__}"
        )
    return value


def load_params(root: Path) -> dict[str, object]:
    """Section 13 defaults overridden by ``<root>/.trama/config.toml`` [params]."""
    params = dict(DEFAULTS)
    config = root / CONFIG_PATH
    if not config.exists():
        return params
    try:
        data = tomllib.loads(config.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise ParamsError(f"{config}: cannot read config: {error}") from error
    section = data.get("params", {})
    if not isinstance(section, dict):
        raise ParamsError(f"{config}: params must be a table ([params])")
    for key, value in section.items():
        if key not in DEFAULTS:
            raise ParamsError(f"{config}: [params] unknown parameter {key}")
        params[key] = _coerce(config, key, value)
    return params
