"""The rule traceability table is regenerated whenever a citation changes."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

TOOL = Path(__file__).resolve().parents[1] / "tools" / "rn_traceability.py"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("rn_traceability", TOOL)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_traceability_table_is_current() -> None:
    tool = _load()
    assert tool.OUTPUT.read_text(encoding="utf-8") == tool.render(), (
        "Stale: run `python3 _trama_dev/tools/rn_traceability.py --write`."
    )


def test_every_defined_rule_has_a_row() -> None:
    tool = _load()
    table = tool.render()
    for rule in tool.defined_rules():
        assert f"| {rule} |" in table
