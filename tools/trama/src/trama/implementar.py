"""T-22: trama implementar - task implementation engine.

Provides `implement_task` that creates task files from plan,
generating empty scaffolds (empty tests, class stubs, etc.).
"""

from __future__ import annotations

import re
from pathlib import Path

from trama.contracts.plan import Plan, Task


def implement_task(task: Task, project_root: Path) -> list[Path]:
    """Implement the files of a task.

    Creates the files listed in ``task.files`` with appropriate skeleton
    code for the layer. Returns list of created paths.
    """
    created: list[Path] = []
    project_root = Path(project_root)

    for file_pattern in task.files:
        slug = _slugify(task.title)
        formatted = file_pattern.replace("{slug}", slug)

        file_path = project_root / formatted
        if file_path.exists():
            continue  # already exists, skip

        file_path.parent.mkdir(parents=True, exist_ok=True)
        content = _scaffold_content(task, slug, file_path)
        file_path.write_text(content, encoding="utf-8")
        created.append(file_path)

    return created


def show_task_status(task_id: str, plan: Plan, board_path: Path | None = None) -> dict:
    """Return task status from plan and board.

    If board is None, status is based only on plan (not implemented = pending,
    implemented = done).
    """
    task = next((t for t in plan.tasks if t.id == task_id), None)
    if not task:
        return {
            "found": False,
            "error": f"Task {task_id} not found in plan",
        }

    status = "pending"
    if board_path and board_path.exists():
        import json

        board = json.loads(board_path.read_text())
        card = next(
            (c for c in board.get("cards", []) if c.get("id") == task_id),
            None,
        )
        if card:
            status = card.get("column", "pending")

    return {
        "found": True,
        "id": task.id,
        "title": task.title,
        "layer": task.layer,
        "files": task.files,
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
    """Generate scaffold content for a task file."""
    class_name = _class_name_from_slug(slug)
    is_test = _is_test_file(file_path)

    if task.layer == "model":
        if is_test:
            return _scaffold_test_model(class_name, slug)
        return (
            '"""\nModel for '
            + slug
            + '.\n"""\n\nfrom pydantic import BaseModel\n\n\nclass '
            + class_name
            + "Model(BaseModel):\n    pass\n"
        )
    if task.layer == "repository":
        if is_test:
            return _scaffold_test_repository(class_name, slug)
        return (
            '"""\nRepository for '
            + slug
            + '.\n"""\n\n\nclass '
            + class_name
            + "Repository:\n    pass\n"
        )
    if task.layer == "service":
        if is_test:
            return _scaffold_test_service(class_name, slug)
        return (
            '"""\nService for '
            + slug
            + '.\n"""\n\n\nclass '
            + class_name
            + "Service:\n    pass\n"
        )
    if task.layer == "controller":
        if is_test:
            return _scaffold_test_controller(class_name, slug)
        return (
            '"""\nController for '
            + slug
            + '.\n"""\n\nfrom fastapi import APIRouter\n\nrouter = APIRouter()\n\n\n@router.get("/")\ndef endpoint():\n    pass\n'
        )
    if task.layer == "view":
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
        + 'Model\n\ndef test_model_created():\n    """Test that the model can be instantiated. TODO: add tests based on acceptance criteria"""\n    assert '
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
