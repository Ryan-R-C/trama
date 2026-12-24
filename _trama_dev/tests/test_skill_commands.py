"""Skills call the installed CLI, not the one in tools/trama (T-49, RN-912).

A project that uses the plugin may have no ``tools/trama/``. The one exception
is the approval command the human types (RN-503): the skills that show it give
both forms, the installed one and the one for a scaffold with ``tools/trama/``.
"""

from __future__ import annotations

import re
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2] / "skills"

PROJECT_PREFIX = "uv run --project tools/trama "
# "uv run" that is not the start of the scaffold form of the approval command.
OTHER_UV_RUN = re.compile(r"uv run\b(?! --project tools/trama trama approve\b)")
INSTALLED_APPROVE = re.compile(rf"(?<!{PROJECT_PREFIX})\btrama approve\b")
SHOW_APPROVAL_COMMAND = ("approve", "orchestrate", "plan", "using-trama")


def test_rn912_skills_call_the_installed_cli() -> None:
    skills = sorted(SKILLS.glob("*/SKILL.md"))
    assert skills, "no SKILL.md found"
    offenders = []
    for skill in skills:
        for n, line in enumerate(skill.read_text(encoding="utf-8").splitlines(), 1):
            runs = line.startswith("allowed-tools") or "!`" in line
            pattern = "uv run" if runs else OTHER_UV_RUN
            if re.search(pattern, line):
                offenders.append(f"{skill.parent.name}:{n}")
    assert offenders == []


def test_rn912_approval_command_is_shown_in_both_forms() -> None:
    for name in SHOW_APPROVAL_COMMAND:
        text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
        assert INSTALLED_APPROVE.search(text), f"{name}: no installed CLI form"
        assert f"{PROJECT_PREFIX}trama approve" in text, f"{name}: no scaffold form"
