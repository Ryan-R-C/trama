"""T-07: templates em templates/ na raiz.

Critério do roadmap: um plano feito a partir do template passa no
``trama validate``. Os templates usam o formato real dos contratos
(frontmatter YAML do plano, molde RN-XXX da spec, ADR com as seções
do contrato), não tabelas decorativas.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from trama.contracts.plan import Plan

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES_DIR = ROOT / "templates"

REQUIRED = [
    "briefing.md",
    "objetivos.md",
    "regras.md",
    "fora-de-escopo.md",
    "plano.md",
    "adr.md",
    "pr.md",
]


def test_all_seven_templates_exist() -> None:
    for name in REQUIRED:
        assert (TEMPLATES_DIR / name).is_file(), f"template ausente: templates/{name}"


def _frontmatter(text: str) -> dict:
    assert text.startswith("---\n"), "template de plano deve abrir com frontmatter YAML"
    _, fm, _ = text.split("---\n", 2)
    data = yaml.safe_load(fm)
    assert isinstance(data, dict)
    return data


def test_plan_template_frontmatter_is_valid_plan() -> None:
    text = (TEMPLATES_DIR / "plano.md").read_text(encoding="utf-8")
    data = _frontmatter(text)
    plan = Plan(**data)
    assert plan.tarefas, "plano do template deve conter ao menos um exemplo de tarefa"


def test_rules_template_uses_rn_mold() -> None:
    text = (TEMPLATES_DIR / "regras.md").read_text(encoding="utf-8")
    for marker in ("Regra:", "Exemplo:", "Teste esperado:", "Origem:"):
        assert marker in text, f"molde RN sem o campo '{marker}'"


def test_adr_template_has_all_sections() -> None:
    text = (TEMPLATES_DIR / "adr.md").read_text(encoding="utf-8")
    for section in (
        "Contexto",
        "Opções consideradas",
        "Decisão",
        "Consequências",
        "Status",
    ):
        assert section in text, f"ADR sem a seção '{section}'"
