"""Installable CLI (T-49, RN-912)."""

from __future__ import annotations

import json
from pathlib import Path

from click.testing import CliRunner
from trama.cli import main

ROOT = Path(__file__).resolve().parents[2]


def _plugin_version() -> str:
    manifest = ROOT / ".claude-plugin" / "plugin.json"
    version = json.loads(manifest.read_text(encoding="utf-8"))["version"]
    assert isinstance(version, str)
    return version


def test_rn912_trama_version_matches_plugin() -> None:
    result = CliRunner().invoke(main, ["--version"])
    assert result.exit_code == 0, result.output
    assert result.output == f"trama {_plugin_version()}\n"
