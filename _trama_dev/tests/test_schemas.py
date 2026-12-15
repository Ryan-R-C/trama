"""T-06: JSON Schemas gerados a partir dos modelos Pydantic.

O roadmap exige os schemas versionados em ``src/trama/schemas/`` (T-06)
e a regeneração com o comando ``trama gen-schemas``. Este teste garante
que os arquivos commitados não divergem dos modelos: se um contrato
mudar sem regenerar os schemas, o teste falha.
"""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel
from trama.contracts.approval import Approval
from trama.contracts.board import Board
from trama.contracts.plan import Plan
from trama.contracts.spec import Spec

SCHEMAS_DIR = (
    Path(__file__).resolve().parents[2]
    / "tools"
    / "trama"
    / "src"
    / "trama"
    / "schemas"
)

MODELS: dict[str, type[BaseModel]] = {
    "approval.schema.json": Approval,
    "board.schema.json": Board,
    "plan.schema.json": Plan,
    "spec.schema.json": Spec,
}


def test_all_four_schemas_exist() -> None:
    for name in MODELS:
        assert (SCHEMAS_DIR / name).is_file(), f"schema ausente: {name}"


def test_committed_schemas_match_models() -> None:
    for name, model in MODELS.items():
        committed = json.loads((SCHEMAS_DIR / name).read_text(encoding="utf-8"))
        generated = json.loads(
            json.dumps(model.model_json_schema(), ensure_ascii=False)
        )
        assert committed == generated, (
            f"{name} diverge do modelo {model.__name__}; rode: uv run trama gen-schemas"
        )
