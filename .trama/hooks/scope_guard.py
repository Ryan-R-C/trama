#!/usr/bin/env python3
"""Hook: guarda-escopo (PreToolUse para Edit|Write) — T-14.

Impede edições fora do escopo da tarefa aprovada. O escopo vem do
arquivo de aprovação do plano (``.trama/approvals/``), gravado por
``trama approve plano``: cada tarefa com seus ``arquivos`` permitidos.

Somente biblioteca padrão (hooks rodam em < 200 ms no projeto que
usa a Trama, sem depender do pacote instalado).

Entrada: JSON via stdin (tool_name, tool_input, cwd, session_id).
Saída: exit 0 (permitir), 2 (bloquear com mensagem no stderr).
"""

import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

# Padrões que sempre passam (config, docs do fluxo).
ALWAYS_ALLOWED_PATTERNS = [
    r"\.claude/.*",
    r"\.trama/approvals/.*",
    r"\.trama/board\.json",
    r"\.trama/hooks/.*",
    r"docs/spec/.*",
    r"docs/plans/.*",
    r"docs/adr/.*",
    r"docs/reviews/.*",
    r"docs/testes/.*",
    r"evals/.*",
    r"README\.md",
    r"CHANGELOG\.md",
    r"pyproject\.toml",
    r"Makefile",
    r"\.gitignore",
    r"\.pre-commit-config\.yaml",
]


def is_always_allowed(file_path: str) -> bool:
    return any(re.match(p, file_path) for p in ALWAYS_ALLOWED_PATTERNS)


def normalize_hash(path: Path) -> str:
    """Hash SHA-256 normalizado (LF, sem espaços no fim das linhas)."""
    raw = path.read_bytes().decode("utf-8", errors="replace")
    raw = raw.replace("\r\n", "\n").replace("\r", "\n")
    normalized = "\n".join(line.rstrip() for line in raw.splitlines())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def get_current_branch(cwd: str) -> str | None:
    if os.environ.get("TRAMA_TEST_BRANCH"):
        return os.environ["TRAMA_TEST_BRANCH"]
    try:
        result = subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if result.returncode == 0:
            branch = result.stdout.strip()
            return branch or None
    except (subprocess.SubprocessError, OSError):
        pass
    return None


def extract_task_id_from_branch(branch: str) -> str | None:
    match = re.search(r"[tT]-(\d{1,3}-\d+)", branch)
    return f"T-{match.group(1).upper()}" if match else None


def find_plan_approval(task_id: str, cwd: str) -> dict[str, Any] | None:
    """Aprovação de plano mais recente cuja tarefa bate (ou sem tarefa)."""
    approvals_dir = Path(cwd) / ".trama" / "approvals"
    if not approvals_dir.exists():
        return None
    candidates: list[tuple[str, dict[str, Any]]] = []
    for file in approvals_dir.glob("plano-*.json"):
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if data.get("tipo") != "plano":
            continue
        if data.get("tarefa") in (None, "", task_id) or _approval_covers(data, task_id):
            candidates.append((str(data.get("em", "")), data))
    if not candidates:
        return None
    candidates.sort(key=lambda item: item[0], reverse=True)
    return candidates[0][1]


def _approval_covers(approval: dict[str, Any], task_id: str) -> bool:
    return any(t.get("id") == task_id for t in approval.get("escopo_tarefas", []) or [])


def allowed_globs_for_task(approval: dict[str, Any], task_id: str) -> list[str]:
    """Globs da tarefa na aprovação; fallback: todos os arquivos do escopo."""
    escopo = approval.get("escopo_tarefas") or []
    for tarefa in escopo:
        if tarefa.get("id") == task_id:
            return list(tarefa.get("arquivos", []) or [])
    globs: list[str] = []
    for tarefa in escopo:
        globs.extend(tarefa.get("arquivos", []) or [])
    return globs


def path_matches_globs(file_path: str, globs: list[str]) -> bool:
    posix = file_path.replace("\\", "/")
    return any(
        fnmatch.fnmatch(posix, g) or fnmatch.fnmatch(posix, f"*/{g}") for g in globs
    )


def main() -> None:
    try:
        input_data = json.load(sys.stdin)
    except json.JSONDecodeError:
        print("❌ Guarda-escopo: JSON inválido na entrada", file=sys.stderr)
        sys.exit(2)

    tool_name = input_data.get("tool_name", "")
    tool_input = input_data.get("tool_input", {}) or {}
    cwd = input_data.get("cwd", os.getcwd())

    if tool_name not in ("Edit", "Write"):
        sys.exit(0)
    file_path = tool_input.get("file_path", "")
    if not file_path:
        sys.exit(0)

    try:
        rel = str(Path(file_path).relative_to(Path(cwd)))
    except ValueError:
        sys.exit(0)
    rel = rel.replace("\\", "/")

    if is_always_allowed(rel):
        sys.exit(0)
    if not rel.startswith("app/"):
        sys.exit(0)

    branch = get_current_branch(cwd)
    if not branch:
        print("❌ Guarda-escopo: não foi possível determinar a branch atual.", file=sys.stderr)
        sys.exit(2)
    task_id = extract_task_id_from_branch(branch)
    if not task_id:
        print(f"❌ Guarda-escopo: branch '{branch}' não segue o padrão de tarefa (t-NNN-N-nome).", file=sys.stderr)
        print("   Crie a branch da tarefa antes de editar código em app/.", file=sys.stderr)
        sys.exit(2)

    approval = find_plan_approval(task_id, cwd)
    if not approval:
        print(f"❌ Guarda-escopo: nenhuma aprovação de plano válida para a tarefa {task_id}.", file=sys.stderr)
        print("   Aprove o plano com: /trama-aprovar plano docs/plans/NNN-slug.md", file=sys.stderr)
        sys.exit(2)

    plan_rel = approval.get("documento", "")
    if plan_rel:
        plan_path = Path(cwd) / plan_rel
        if plan_path.exists() and normalize_hash(plan_path) != approval.get("sha256", ""):
            print("❌ Guarda-escopo: o plano foi modificado após a aprovação (hash não confere).", file=sys.stderr)
            print(f"   Reaprove o plano com: /trama-aprovar plano {plan_rel}", file=sys.stderr)
            sys.exit(2)

    allowed = allowed_globs_for_task(approval, task_id)
    if not allowed:
        print("❌ Guarda-escopo: aprovação sem escopo de arquivos (reprove o plano).", file=sys.stderr)
        sys.exit(2)
    if path_matches_globs(rel, allowed):
        sys.exit(0)

    print(f"❌ Guarda-escopo: edição bloqueada para '{rel}'.", file=sys.stderr)
    print(f"   Tarefa: {task_id}", file=sys.stderr)
    print("   Arquivos permitidos no plano:", file=sys.stderr)
    for glob in sorted(set(allowed)):
        print(f"     - {glob}", file=sys.stderr)
    print("   Para editar este arquivo, atualize o plano e reaprove com /trama-aprovar.", file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    main()
