"""Skill commands run from the scaffold root, where only tools/trama has a pyproject."""

from __future__ import annotations

from pathlib import Path

SKILLS = (
    Path(__file__).resolve().parents[2] / "tools" / "trama" / "src" / "trama" / "skills"
)


def test_skill_bodies_call_trama_through_its_project():
    offenders = []
    for skill in sorted(SKILLS.glob("*/SKILL.md")):
        for n, line in enumerate(skill.read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("allowed-tools"):
                continue
            if "uv run trama" in line:
                offenders.append(f"{skill.parent.name}:{n}")
    assert offenders == []
