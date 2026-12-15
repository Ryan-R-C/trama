"""Geração dos JSON Schemas dos contratos (T-06).

Os schemas são artefatos versionados em ``src/trama/schemas/`` para que
ferramentas sem Python possam validar os arquivos de contrato. A fonte
da verdade continua sendo os modelos Pydantic; este módulo apenas
materializa ``model_json_schema()`` de cada contrato.
"""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel

from trama.contracts.approval import Approval
from trama.contracts.board import Board
from trama.contracts.plan import Plan
from trama.contracts.spec import Spec

SCHEMAS_DIR = Path(__file__).resolve().parent / "schemas"

CONTRACT_MODELS: dict[str, type[BaseModel]] = {
    "approval.schema.json": Approval,
    "board.schema.json": Board,
    "plan.schema.json": Plan,
    "spec.schema.json": Spec,
}


def generate_schemas(schemas_dir: Path | None = None) -> list[Path]:
    """Escreve os quatro JSON Schemas e retorna os caminhos escritos."""
    target = schemas_dir or SCHEMAS_DIR
    target.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for filename, model in CONTRACT_MODELS.items():
        path = target / filename
        schema = model.model_json_schema()
        path.write_text(
            json.dumps(schema, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        written.append(path)
    return written
