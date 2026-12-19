"""Skill commands run from the scaffold root, where only tools/trama has a pyproject."""

from __future__ import annotations

from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2] / "skills"


def test_skill_bodies_call_trama_through_its_project():
    skills = sorted(SKILLS.glob("*/SKILL.md"))
    assert skills, "no SKILL.md found"
    offenders = []
    for skill in skills:
        for n, line in enumerate(skill.read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("allowed-tools"):
                continue
            if "uv run trama" in line:
                offenders.append(f"{skill.parent.name}:{n}")
    assert offenders == []
