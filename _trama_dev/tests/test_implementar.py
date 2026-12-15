"""T-22: tests for implementar module."""

from __future__ import annotations

from pathlib import Path

from trama.contracts.plan import Plan, Task
from trama.implementar import implement_task, show_task_status


def test_implement_task_creates_scaffold_files(tmp_path: Path) -> None:
    task = Task(
        id="T-001-1",
        titulo="Criar modelo de usuario",
        camada="model",
        arquivos=["app/models/{slug}.py", "tests/models/test_{slug}.py"],
        aceite=["Modelo Pydantic criado"],
        testes=["test_model_user_created"],
    )

    created = implement_task(task, tmp_path)
    assert len(created) == 2

    model_file = tmp_path / "app/models/criar-modelo-de-usuario.py"
    assert model_file.exists()
    content = model_file.read_text()
    assert '"""' in content
    assert "Model for criar-modelo-de-usuario." in content
    assert "CriarModeloDeUsuarioModel" in content

    test_file = tmp_path / "tests/models/test_criar-modelo-de-usuario.py"
    assert test_file.exists()
    test_content = test_file.read_text()
    assert '"""' in test_content
    assert "Tests for CriarModeloDeUsuarioModel" in test_content
    assert "def test_model_created():" in test_content
    assert "def test_criar-modelo-de-usuario():" in test_content


def test_show_task_status_returns_correct_data(tmp_path: Path) -> None:
    plan = Plan(
        id="001",
        titulo="Usuario",
        spec_sha256="abc123",
        rn=["RN-001"],
        tarefas=[
            Task(
                id="T-001-1",
                titulo="Criar modelo",
                camada="model",
                arquivos=["app/models/{slug}.py"],
            )
        ],
        riscos=[],
    )

    result = show_task_status("T-001-1", plan)
    assert result["encontrado"] is True
    assert result["id"] == "T-001-1"
    assert result["titulo"] == "Criar modelo"
    assert result["status"] == "pendente"


def test_show_task_status_not_found(tmp_path: Path) -> None:
    plan = Plan(
        id="001",
        titulo="Usuario",
        spec_sha256="abc123",
        rn=["RN-001"],
        tarefas=[],
        riscos=[],
    )

    result = show_task_status("T-999-1", plan)
    assert result["encontrado"] is False
    assert "não encontrada" in result["erro"]
