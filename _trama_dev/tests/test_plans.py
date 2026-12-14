"""T-11: módulo plans.py — criação de planos (trama plan new).

Critério: plano válido gerado a partir de um spec aprovado; cada tarefa
em uma camada e com até 5 arquivos; um cartão por tarefa no quadro.
"""

from __future__ import annotations

from pathlib import Path

from trama.contracts.plan import Plan
from trama.contracts.spec import RegraNegocio, Spec
from trama.plans import create_plan, next_plan_number, write_plan_file


def _spec() -> Spec:
    return Spec(
        briefing="Sistema de quadro Kanban com limite por coluna",
        objetivos=["Limitar cartões por coluna", "Mostrar contagem"],
        regras=[
            RegraNegocio(
                id="RN-01",
                regra="Uma coluna com limite N não aceita o cartão N+1",
                exemplo="limite 3 e 3 cartões; mover um quarto devolve erro",
                teste_esperado="test_rn01_recusa_cartao_acima_do_limite",
                origem="entrevista de 2026-12-12",
            )
        ],
    )


def test_next_plan_number_pads_and_increments(tmp_path: Path) -> None:
    plans_dir = tmp_path / "docs" / "plans"
    plans_dir.mkdir(parents=True)
    assert next_plan_number(plans_dir) == 1
    (plans_dir / "001-limite.md").write_text("---\n---\n", encoding="utf-8")
    assert next_plan_number(plans_dir) == 2


def test_create_plan_builds_one_task_per_rn(tmp_path: Path) -> None:
    plan = create_plan(_spec(), plans_dir=tmp_path)
    assert isinstance(plan, Plan)
    assert len(plan.tarefas) == len(_spec().regras)
    assert plan.rn == ["RN-01"]
    assert plan.spec_sha256 and len(plan.spec_sha256) == 64


def test_create_plan_task_respects_max_five_files(tmp_path: Path) -> None:
    plan = create_plan(_spec(), plans_dir=tmp_path)
    for task in plan.tarefas:
        assert len(task.arquivos) <= 5, f"{task.id} excede 5 arquivos"
        assert task.camada in {"model", "repository", "service", "controller", "view"}


def test_write_plan_file_frontmatter_passes_plan_model(tmp_path: Path) -> None:
    import yaml

    plan = create_plan(_spec(), plans_dir=tmp_path)
    path = write_plan_file(plan, plans_dir=tmp_path)
    assert path.is_file()
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n")
    data = yaml.safe_load(text.split("---", 2)[1])
    assert Plan(**data).id == plan.id
