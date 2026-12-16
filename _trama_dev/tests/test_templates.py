"""T-07: templates in templates/ at the root.

Roadmap criterion: a plan built from the template passes ``trama validate``.
Templates use the real contract format (plan YAML frontmatter, spec RN-XXX
mold, ADR with the contract sections), not decorative tables.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from trama.contracts.plan import Plan

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES_DIR = ROOT / "templates"

REQUIRED = [
    "briefing.md",
    "objectives.md",
    "rules.md",
    "out-of-scope.md",
    "plan.md",
    "adr.md",
    "pr.md",
]


def test_all_seven_templates_exist() -> None:
    for name in REQUIRED:
        assert (TEMPLATES_DIR / name).is_file(), f"missing template: templates/{name}"


def _frontmatter(text: str) -> dict:
    assert text.startswith("---\n"), "plan template must open with YAML frontmatter"
    _, fm, _ = text.split("---\n", 2)
    data = yaml.safe_load(fm)
    assert isinstance(data, dict)
    return data


def test_plan_template_frontmatter_is_valid_plan() -> None:
    text = (TEMPLATES_DIR / "plan.md").read_text(encoding="utf-8")
    data = _frontmatter(text)
    plan = Plan(**data)
    assert plan.tasks, "template plan must contain at least one example task"


def test_rules_template_uses_rn_mold() -> None:
    text = (TEMPLATES_DIR / "rules.md").read_text(encoding="utf-8")
    for marker in ("Rule:", "Example:", "Expected test:", "Source:"):
        assert marker in text, f"RN mold missing the '{marker}' field"


def test_adr_template_has_all_sections() -> None:
    text = (TEMPLATES_DIR / "adr.md").read_text(encoding="utf-8")
    for section in (
        "Context",
        "Options considered",
        "Decision",
        "Consequences",
        "Status",
    ):
        assert section in text, f"ADR missing the '{section}' section"
