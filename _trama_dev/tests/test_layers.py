"""T-20: skeleton fastapi-mvc com as cinco camadas (roadmap Fase 2).

``generate_skeleton`` deve devolver o app pronto: pacotes de camada
model/repository/service/controller/view (criei/), ``main.py`` mínimo,
``pyproject.toml`` com as dev deps acordadas (pytest --cov, ruff) e
``.importlinter`` com o contrato de fronteira (camadas só referenciam
as próximas — no fastapi-mvc, ``view`` é a camada superior).
"""

from __future__ import annotations

from trama.contracts.spec import RegraNegocio, Spec
from trama.skills.trama_arquitetura import generate_skeleton

CAMADAS = ("model", "repository", "service", "controller", "view")


def _spec() -> Spec:
    return Spec(
        briefing="Aplicação exemplo de tarefas",
        objetivos=["Gerenciar tarefas"],
        regras=[
            RegraNegocio(
                id="RN-001",
                regra="Criar tarefa com título",
                exemplo="POST /tarefas cria a tarefa",
                teste_esperado="test_rn001_cria_tarefa",
                origem="entrevista",
            )
        ],
    )


def test_skeleton_cria_pacotes_de_camada() -> None:
    files = generate_skeleton(_spec(), "MinhaAplicacao")

    for camada in CAMADAS:
        assert f"app/{camada}/__init__.py" in files, f"pacote ausente: {camada}/"
    assert "app/main.py" in files


def test_skeleton_pyproject_declara_dev_deps() -> None:
    files = generate_skeleton(_spec(), "MinhaAplicacao")

    pyproject = files["pyproject.toml"]
    assert "pytest" in pyproject and "--cov" in pyproject
    assert "ruff" in pyproject


def test_skeleton_tem_importlinter_com_fronteira() -> None:
    files = generate_skeleton(_spec(), "MinhaAplicacao")

    assert ".importlinter" in files
    texto = files[".importlinter"]
    assert "root_package" in texto and "layers" in texto
    for camada in CAMADAS:
        assert f".{camada}" in texto
