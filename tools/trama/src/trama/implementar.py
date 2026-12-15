"""T-22: trama implementar - motor de implementação de tarefas.

Fornece `implement_task` que cria os arquivos de uma tarefa a partir do
plano, gerando scaffolds vazios (tests vazios, stubs de classe, etc.).
"""

from __future__ import annotations

import re
from pathlib import Path

from trama.contracts.plan import Plan, Task


def implement_task(task: Task, project_root: Path) -> list[Path]:
    """Implementa os arquivos de uma tarefa.

    Cria os arquivos listados em ``task.arquivos`` com código de esqueleto
    apropriado para a camada. Devolve a lista de caminhos criados.
    """
    created: list[Path] = []
    project_root = Path(project_root)

    for file_pattern in task.arquivos:
        slug = _slugify(task.titulo)
        formatted = file_pattern.replace("{slug}", slug)

        file_path = project_root / formatted
        if file_path.exists():
            continue  # já existe, pular

        file_path.parent.mkdir(parents=True, exist_ok=True)
        content = _scaffold_content(task, slug, file_path)
        file_path.write_text(content, encoding="utf-8")
        created.append(file_path)

    return created


def show_task_status(task_id: str, plan: Plan, board_path: Path | None = None) -> dict:
    """Retorna o status de uma tarefa a partir do plano e board.

    Se board for None, o status é apenas baseado no plano (não implementado
    = pendente, implementado = concluído).
    """
    task = next((t for t in plan.tarefas if t.id == task_id), None)
    if not task:
        return {
            "encontrado": False,
            "erro": f"Tarefa {task_id} não encontrada no plano",
        }

    status = "pendente"
    if board_path and board_path.exists():
        import json

        board = json.loads(board_path.read_text())
        card = next(
            (c for c in board.get("cartoes", []) if c.get("id") == task_id),
            None,
        )
        if card:
            status = card.get("coluna", "pendente")

    return {
        "encontrado": True,
        "id": task.id,
        "titulo": task.titulo,
        "camada": task.camada,
        "arquivos": task.arquivos,
        "status": status,
    }


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "item"


def _class_name_from_slug(slug: str) -> str:
    """Convert slug 'usuario' to 'Usuario' or 'nome_completo' to 'NomeCompleto'."""
    parts = slug.split("-")
    return "".join(p.title() for p in parts)


def _is_test_file(file_path: Path) -> bool:
    """Check if file is in a tests directory."""
    parts = file_path.parts
    return "tests" in parts


def _scaffold_content(task: Task, slug: str, file_path: Path) -> str:
    """Gera o conteúdo scaffolido para um arquivo de tarefa."""
    class_name = _class_name_from_slug(slug)
    is_test = _is_test_file(file_path)

    if task.camada == "model":
        if is_test:
            return _scaffold_test_model(class_name, slug)
        return (
            '"""\nModel for '
            + slug
            + '.\n"""\n\nfrom pydantic import BaseModel\n\n\nclass '
            + class_name
            + "Model(BaseModel):\n    pass\n"
        )
    if task.camada == "repository":
        if is_test:
            return _scaffold_test_repository(class_name, slug)
        return (
            '"""\nRepository for '
            + slug
            + '.\n"""\n\n\nclass '
            + class_name
            + "Repository:\n    pass\n"
        )
    if task.camada == "service":
        if is_test:
            return _scaffold_test_service(class_name, slug)
        return (
            '"""\nService for '
            + slug
            + '.\n"""\n\n\nclass '
            + class_name
            + "Service:\n    pass\n"
        )
    if task.camada == "controller":
        if is_test:
            return _scaffold_test_controller(class_name, slug)
        return (
            '"""\nController for '
            + slug
            + '.\n"""\n\nfrom fastapi import APIRouter\n\nrouter = APIRouter()\n\n\n@router.get("/")\ndef endpoint():\n    pass\n'
        )
    if task.camada == "view":
        if is_test:
            return "# Template tests placeholder\n"
        return "<!-- Template " + slug + " -->\n<div></div>\n"
    return "# Placeholder\n"


def _scaffold_test_model(class_name: str, slug: str) -> str:
    """Scaffold for model test file."""
    test_name = "test_" + slug
    return (
        '"""\nTests for '
        + class_name
        + 'Model."""\n\nimport pytest\nfrom app.models.'
        + slug
        + " import "
        + class_name
        + 'Model\n\n\ndef test_model_created():\n    """Test that the model can be instantiated."""\n    # TODO: add tests based on acceptance criteria\n    assert '
        + class_name
        + "Model is not None\n\ndef "
        + test_name
        + '():\n    """Test placeholder from RN."""\n    pass\n'
    )


def _scaffold_test_repository(class_name: str, slug: str) -> str:
    """Scaffold for repository test file."""
    return (
        '"""\nTests for '
        + class_name
        + 'Repository."""\n\nimport pytest\n\n\nclass Test'
        + class_name
        + 'Repository:\n    def test_placeholder(self):\n        """Test placeholder."""\n        pass\n'
    )


def _scaffold_test_service(class_name: str, slug: str) -> str:
    """Scaffold for service test file."""
    return (
        '"""\nTests for '
        + class_name
        + 'Service."""\n\nimport pytest\n\n\nclass Test'
        + class_name
        + 'Service:\n    def test_placeholder(self):\n        """Test placeholder."""\n        pass\n'
    )


def _scaffold_test_controller(class_name: str, slug: str) -> str:
    """Scaffold for controller test file."""
    return (
        '"""\nTests for '
        + class_name
        + 'Controller."""\n\nimport pytest\n\n\ndef test_endpoint_exists():\n    """Test that the endpoint exists."""\n    pass\n'
    )
