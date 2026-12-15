"""T-06: `trama validate` sobre documentos reais (frontmatter, erros por campo).

Critério do roadmap: exemplos válidos passam; arquivos inválidos falham
com mensagem que diz o campo e o motivo. O comando roda via subprocess
no binário instalado do projeto (`uv run --project tools/trama trama`).
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _run_validate(doc_type: str, path: Path) -> subprocess.CompletedProcess[str]:
    TRAMA = ROOT / "tools" / "trama" / ".venv" / "Scripts" / "trama.exe"
    if TRAMA.is_file():
        cmd = [str(TRAMA), "validate", doc_type, str(path)]
    else:
        cmd = [sys.executable, "-m", "trama.cli", "validate", doc_type, str(path)]
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=60,
        cwd=ROOT,
        env={
            **__import__("os").environ,
            "PYTHONPATH": str(ROOT / "tools" / "trama" / "src"),
        },
        check=False,
    )


def test_validate_accepts_plan_template() -> None:
    result = _run_validate("plan", ROOT / "templates" / "plano.md")
    assert result.returncode == 0, result.stdout + result.stderr


def test_validate_rejects_plan_without_tarefas_naming_field() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        bad = Path(tmp) / "plano-invalido.md"
        bad.write_text(
            "---\nid: '999'\ntitulo: Sem tarefas\n"
            "spec_sha256: '" + "a" * 64 + "'\n---\n\n# corpo\n",
            encoding="utf-8",
        )
        result = _run_validate("plan", bad)
    assert result.returncode != 0
    assert "tarefas" in (result.stdout + result.stderr)


def test_validate_rejects_approval_with_short_sha256() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        bad = Path(tmp) / "approval.json"
        bad.write_text(
            json.dumps(
                {
                    "versao": 1,
                    "tipo": "plano",
                    "documento": "docs/plans/001-x.md",
                    "sha256": "abc",
                    "aprovado_por": "Ryan Costa <ryan@exemplo.com>",
                    "em": "2026-12-14T15:02:11-03:00",
                    "origem": "local",
                }
            ),
            encoding="utf-8",
        )
        result = _run_validate("approval", bad)
    assert result.returncode != 0
    assert "sha256" in (result.stdout + result.stderr)
