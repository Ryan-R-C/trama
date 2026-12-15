"""Skill trama-plano: generates plans from the approved spec (T-11).

The logic lives in ``trama.plans`` (command ``trama plan new``); this
skill re-exports generation for whoever calls it as a skill.
"""

from pathlib import Path

from trama.contracts.spec import Spec
from trama.plans import create_plan, write_plan_file


def generate_plan(spec: Spec, name: str = "") -> Path:
    """Generates a plan from the spec and returns the file path."""
    plan = create_plan(spec, Path("docs/plans"), title=name or "")
    plan_path = write_plan_file(plan, Path("docs/plans"))
    return plan_path
