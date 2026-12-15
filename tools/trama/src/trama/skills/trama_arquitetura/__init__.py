"""Skill trama-arquitetura: Gera esqueleto FastAPI-MVC para o projeto (T-20).

As cinco camadas da convenção ``fastapi-mvc`` (roadmap Fase 2) viram
pacotes em ``app/<camada>/`` — a mesma árvore de ``app/models/...`` que
o ``trama plan`` já emite nos planos (RN-1: camada única por tarefa, ≤5
arquivos). ``main.py`` sobe o app com os routers montados; o
``.importlinter`` gerado proíbe camada de referenciar a seguinte
(view > controller > service > repository > model) e mantém o
``trama plan``/``trama validate`` fora do app.
"""

from __future__ import annotations

from trama.contracts.spec import Spec

LAYERS = ("model", "repository", "service", "controller", "view")


def generate_skeleton(spec: Spec, project_name: str = "MinhaAplicacao") -> dict:
    """Gera o dicionário de arquivos do esqueleto FastAPI-MVC.

    Devolve caminhos relativos (``app/...``, ``pyproject.toml``) para
    conteúdo; ``spec`` é aceito para a API uniforme das skills — o nome
    do pacote vem de ``project_name``.
    """
    del (
        spec
    )  # o esqueleto inicial é agnóstico às regras; a derivação por RN é etapa posterior
    pkg_name = project_name.lower().replace(" ", "_")

    files: dict[str, str] = {}

    # Pacotes de camada (vazio por ora; cada tarefa preenche a sua).
    for camada in LAYERS:
        files[f"app/{camada}/__init__.py"] = ""

    files["app/main.py"] = f'''from fastapi import FastAPI

# Routers de camada: importe aqui apenas os controllers já criados.
# from app.controller import router_xxx  # noqa: F401

app = FastAPI(title="{project_name}")


@app.get("/")
def read_root():
    return {{"message": "Bem-vindo ao {project_name}"}}
'''

    files["pyproject.toml"] = f'''[project]
name = "{pkg_name}"
version = "0.1.0"
description = "Gerado por Trama"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.100.0",
    "uvicorn>=0.20.0",
    "pydantic>=2.0.0",
]

[dependency-groups]
dev = [
    "pytest>=8",
    "pytest-cov>=4",
    "ruff>=0.5.0",
]

[tool.pytest.ini_options]
addopts = "--cov=app --cov-report=term-missing"
testpaths = ["tests"]
'''

    fronteira = (
        "# Fronteira de camadas fastapi-mvc (T-20): camada só referencia as seguintes.\n"
        "[importlinter]\n"
        "root_package = app\n"
        "\n"
        "[importlinter:contract:layers-boundary]\n"
        "name = Layers boundary\n"
        "type = layers\n"
        "layers =\n"
        "    app.view\n"
        "    app.controller\n"
        "    app.service\n"
        "    app.repository\n"
        "    app.model\n"
    )
    files[".importlinter"] = fronteira

    return files
