"""The rule traceability table is regenerated whenever a citation changes."""

from __future__ import annotations

import importlib.util
import re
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


def test_rules_are_read_from_the_area_files() -> None:
    tool = _load()
    names = [path.name for path in tool.area_files()]
    assert names, "No area files in _trama_dev/docs/rules/."
    assert "README.md" not in names
    assert "traceability.md" not in names
    # Each area file holds one numbered section, in the file's order.
    for number, path in enumerate(tool.area_files(), start=1):
        assert path.name.startswith(f"{number:02d}-")
        first = path.read_text(encoding="utf-8").splitlines()[0]
        assert first.startswith(f"## {number}. ")


def test_rule_ids_are_unique() -> None:
    tool = _load()
    rules = tool.defined_rules()
    assert len(rules) == len(set(rules))


def test_index_lists_every_area_file() -> None:
    tool = _load()
    index = (tool.RULES_DIR / "README.md").read_text(encoding="utf-8")
    for path in tool.area_files():
        assert f"]({path.name})" in index


def test_four_digit_rules_are_counted() -> None:
    tool = _load()
    text = "".join(path.read_text(encoding="utf-8") for path in tool.area_files())
    # Every bold rule heading in the area files is a defined rule, whatever its width.
    headings = re.findall(r"^\*\*(RN-\d+)\b", text, re.MULTILINE)
    assert headings, "No rule headings found."
    assert sorted(headings) == sorted(tool.defined_rules())
