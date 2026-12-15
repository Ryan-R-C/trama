"""T-14: aprovação de plano grava o escopo por tarefa (contrato do hook).

Critério do roadmap: ``trama approve plano`` passa a gravar o escopo de
cada tarefa no arquivo de aprovação; edição fora da lista é bloqueada
com a lista permitida na mensagem (hook guarda-escopo, PreToolUse).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import yaml
from trama.approvals import record_approval
from trama.cli_helpers import load_plan_document

HOOK = Path(__file__).resolve().parents[2] / ".trama" / "hooks" / "guarda_escopo.py"
PLAN_REL = "docs/plans/003-limitar-cartoes-por-coluna.md"
APPROVED_AT = "2026-12-14T16:40:00-03:00"


def _write_plan(root: Path) -> Path:
    plan = root / PLAN_REL
    plan.parent.mkdir(parents=True, exist_ok=True)
    doc = {
        "id": "003",
        "titulo": "Limitar cartões por coluna",
        "spec_sha256": "a" * 64,
        "rn": ["RN-07"],
        "tarefas": [
            {
                "id": "T-003-1",
                "titulo": "Recusar cartão em coluna cheia",
                "camada": "service",
                "arquivos": [
                    "app/services/column_service.py",
                    "tests/services/test_column_service.py",
                ],
                "aceite": ["mover para coluna cheia falha com mensagem"],
                "testes": ["test_rn07_coluna_cheia_recusa"],
            }
        ],
        "riscos": [],
    }
    plan.write_text(
        "---\n" + yaml.safe_dump(doc, sort_keys=False) + "---\n\n# Plano\n",
        encoding="utf-8",
    )
    return plan


def _record_plan_approval(root: Path) -> Path:
    return record_approval(
        root=root,
        tipo="plano",
        documento=PLAN_REL,
        aprovado_por="Ryan <r@exemplo.com>",
        origem="local",
        em=APPROVED_AT,
    )


def _run_hook(payload: dict, cwd: Path) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "TRAMA_TEST_BRANCH": "t-003-1-limitar-coluna"}
    return subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=str(cwd),
        env=env,
        timeout=30,
        check=False,
    )


def test_load_plan_document_extracts_scope(tmp_path: Path) -> None:
    plan_path = _write_plan(tmp_path)
    plano = load_plan_document(plan_path)
    assert plano["tarefas"][0]["arquivos"] == [
        "app/services/column_service.py",
        "tests/services/test_column_service.py",
    ]


def test_plan_approval_records_scope_per_task(tmp_path: Path) -> None:
    _write_plan(tmp_path)
    path = _record_plan_approval(tmp_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["tipo"] == "plano"
    escopo = {t["id"]: t["arquivos"] for t in data["escopo_tarefas"]}
    assert escopo == {
        "T-003-1": [
            "app/services/column_service.py",
            "tests/services/test_column_service.py",
        ]
    }
    assert data["tarefa"] == "T-003-1"


def test_hook_allows_edit_in_scope(tmp_path: Path) -> None:
    _write_plan(tmp_path)
    _record_plan_approval(tmp_path)
    result = _run_hook(
        {
            "tool_name": "Edit",
            "tool_input": {
                "file_path": str(tmp_path / "app/services/column_service.py")
            },
            "cwd": str(tmp_path),
        },
        cwd=tmp_path,
    )
    assert result.returncode == 0, result.stderr


def test_hook_blocks_edit_out_of_scope_listing_allowed(tmp_path: Path) -> None:
    _write_plan(tmp_path)
    _record_plan_approval(tmp_path)
    result = _run_hook(
        {
            "tool_name": "Edit",
            "tool_input": {"file_path": str(tmp_path / "app/api/v1/columns.py")},
            "cwd": str(tmp_path),
        },
        cwd=tmp_path,
    )
    assert result.returncode == 2
    assert "app/services/column_service.py" in result.stderr


def test_hook_blocks_when_plan_changed_after_approval(tmp_path: Path) -> None:
    plan_path = _write_plan(tmp_path)
    _record_plan_approval(tmp_path)
    plan_path.write_text(
        plan_path.read_text(encoding="utf-8") + "\nMudou.\n", encoding="utf-8"
    )
    result = _run_hook(
        {
            "tool_name": "Edit",
            "tool_input": {
                "file_path": str(tmp_path / "app/services/column_service.py")
            },
            "cwd": str(tmp_path),
        },
        cwd=tmp_path,
    )
    assert result.returncode == 2
    assert "modificado" in result.stderr.lower() or "hash" in result.stderr.lower()
