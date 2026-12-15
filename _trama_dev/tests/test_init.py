"""T-21: trama init gera o projeto inteiro num só comando.

Tracer bullet: ``trama.init_project.init_project(dest, briefing, name)`` cria o
esqueleto fastapi-mvc (T-20), o plano em ``docs/plans/NNN-slug.md`` com
frontmatter válido (hash do spec) e o quadro em ``.trama/board.json``.
"""

from __future__ import annotations

import json
from pathlib import Path

from trama.contracts.board import Board
from trama.contracts.plan import Plan
from trama.init_project import init_project

BRIEFING = """# Lista de Tarefas

## Objetivos

- Gerenciar tarefas

RN-001: Criar tarefa com título
RN-002: Listar tarefas do usuário
"""

CAMADAS = ("model", "repository", "service", "controller", "view")


def _briefing(tmp_path: Path) -> Path:
    p = tmp_path / "briefing.md"
    p.write_text(BRIEFING, encoding="utf-8")
    return p


def _frontmatter(text: str) -> dict:
    assert text.startswith("---\n"), "plano deve abrir com frontmatter YAML"
    _, fm, _ = text.split("---\n", 2)
    import yaml

    data = yaml.safe_load(fm)
    assert isinstance(data, dict)
    return data


def test_init_cria_skeleton_board_e_plano(tmp_path: Path) -> None:
    result = init_project(tmp_path / "app", _briefing(tmp_path), "Lista de Tarefas")

    for camada in CAMADAS:
        assert (tmp_path / "app" / "app" / camada / "__init__.py").is_file()
    assert (tmp_path / "app" / "app" / "main.py").is_file()
    assert (tmp_path / "app" / "pyproject.toml").is_file()
    assert (tmp_path / "app" / ".importlinter").is_file()

    board = Board(
        **json.loads((tmp_path / "app" / ".trama" / "board.json").read_text())
    )
    assert len(board.colunas) == 7
    assert result.board_path == tmp_path / "app" / ".trama" / "board.json"

    plan_files = list((tmp_path / "app" / "docs" / "plans").glob("001-*.md"))
    assert len(plan_files) == 1
    plan = Plan(**_frontmatter(plan_files[0].read_text(encoding="utf-8")))
    assert plan.spec_sha256
    assert [t.camada for t in plan.tarefas] == ["model", "repository"]
