"""Generation of contract JSON Schemas (T-06).

Schemas are versioned artifacts in ``src/trama/schemas/`` so tools
without Python can validate contract files. The source of truth remains
the Pydantic models; this module only materializes ``model_json_schema()``
for each contract.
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
    """Write the four JSON Schemas and return the written paths."""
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


if __name__ == "__main__":  # pragma: no cover
    for p in generate_schemas():
        print(f"schema written: {p}")
