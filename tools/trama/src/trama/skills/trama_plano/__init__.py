"""Skill trama-plano: gera planos a partir da spec aprovada (T-11).

A lógica vive em ``trama.plans`` (comando ``trama plan new``); esta
skill re-exporta a geração para quem a chama como skill.
"""

from pathlib import Path

from trama.contracts.spec import Spec
from trama.plans import create_plan, write_plan_file


def generate_plan(spec: Spec, name: str = "") -> Path:
    """Gera um plano a partir do spec e devolve o caminho do arquivo."""
    plan = create_plan(spec, Path("docs/plans"), titulo=name or "")
    plan_path = write_plan_file(plan, Path("docs/plans"))
    return plan_path
