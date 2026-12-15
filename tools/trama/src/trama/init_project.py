"""T-21: ``trama init`` como módulo (engine reutilizada pelo CLI).

``init_project`` é o motor do comando ``trama init``: extrai o spec do
briefing, gera o plano (``docs/plans/NNN-slug.md`` com frontmatter e
hash do spec), grava o esqueleto fastapi-mvc (T-20) e inicializa o
quadro em ``.trama/board.json``. Idempotente: rodar de novo pula o
número do plano e reaproveita o quadro existente.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from trama.board import init_board
from trama.contracts.spec import Spec
from trama.plans import create_plan, write_plan_file
from trama.skills.trama_arquitetura import generate_skeleton
from trama.skills.trama_entrevista import extract_spec_from_briefing


@dataclass(frozen=True)
class InitResult:
    """Resumo do que ``init_project`` criou."""

    spec: Spec
    plan_path: Path
    board_path: Path
    files: tuple[str, ...]


def init_project(dest: Path, briefing_path: Path, name: str) -> InitResult:
    """Gera o projeto completo em ``dest`` a partir do briefing."""
    dest = Path(dest)
    spec = extract_spec_from_briefing(Path(briefing_path), name)

    plans_dir = dest / "docs" / "plans"
    plan = create_plan(spec, plans_dir, titulo=name)
    plan_path = write_plan_file(plan, plans_dir)

    files = generate_skeleton(spec, name)
    for rel, conteudo in files.items():
        alvo = dest / rel
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_text(conteudo, encoding="utf-8")

    board_path = dest / ".trama" / "board.json"
    init_board(board_path)

    return InitResult(
        spec=spec,
        plan_path=plan_path,
        board_path=board_path,
        files=tuple(sorted(files)),
    )
