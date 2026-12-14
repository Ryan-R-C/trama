"""Skill trama-arquitetura: Gera esqueleto FastAPI-MVC para o projeto."""

from pathlib import Path
from trama.contracts.spec import Spec


def generate_skeleton(spec: Spec, project_name: str = "MinhaAplicacao") -> dict:
    """Gera o dicionário de arquivos do esqueleto FastAPI-MVC."""
    pkg_name = project_name.lower().replace(" ", "_")
    
    files = {}
    
    # main.py
    files[f"src/{pkg_name}/main.py"] = f'''from fastapi import FastAPI

app = FastAPI(title="{project_name}")

@app.get("/")
def read_root():
    return {{"message": "Bem-vindo ao {project_name}"}}
'''

    # requirements/pyproject
    files["pyproject.toml"] = f'''[project]
name = "{pkg_name}"
version = "0.1.0"
description = "Gerado por Trama"
dependencies = [
    "fastapi>=0.100.0",
    "uvicorn>=0.20.0",
    "pydantic>=2.0.0"
]
'''

    return files
