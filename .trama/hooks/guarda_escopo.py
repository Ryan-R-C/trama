#!/usr/bin/env python3
"""Hook: Guarda-escopo (PreToolUse para Edit|Write).

Este hook impede edicoes fora do escopo da tarefa aprovada.
Ele e invocado pelo sandbox do Claude Code via .claude/settings.json
e verifica se o arquivo editado esta na lista de arquivos permitidos
pelo plano aprovado da tarefa atual.

Entrada: JSON via stdin com tool_name, tool_input, cwd, session_id.
Saida: exit code 0 (permitir), 2 (bloquear com mensagem no stderr).
"""

import json
import os
import re
import sys
import subprocess
from pathlib import Path
from typing import Optional, List, Dict, Any


# Padrões de arquivos que sempre passam (config, docs, etc.)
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
    """Verifica se o arquivo esta na lista de sempre permitidos."""
    for pattern in ALWAYS_ALLOWED_PATTERNS:
        if re.match(pattern, file_path):
            return True
    return False


def get_current_branch(cwd: str) -> Optional[str]:
    """Obtem o nome da branch atual do git."""
    try:
        result = subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            branch = result.stdout.strip()
            return branch if branch else None
    except Exception:
        pass
    return None


def extract_task_id_from_branch(branch: str) -> Optional[str]:
    """Extrai o ID da tarefa do nome da branch (ex: t-003-2-coluna-cheia -> T-003-2)."""
    # Padrao: t-XXX-N ou T-XXX-N
    match = re.search(r"[tT]-(\d{1,3}-\d+)", branch)
    if match:
        return f"T-{match.group(1).upper()}"
    return None


def find_plan_approval(task_id: str, cwd: str) -> Optional[Dict[str, Any]]:
    """Procura a aprovacao mais recente do plano para a tarefa."""
    approvals_dir = Path(cwd) / ".trama" / "approvals"
    if not approvals_dir.exists():
        return None

    approvals = []
    for file in approvals_dir.glob("*.json"):
        try:
            with open(file, "r", encoding="utf-8") as f:
                data = json.load(f)
                if data.get("tipo") == "plano" and data.get("tarefa") == task_id:
                    approvals.append((file.stat().st_mtime, data, file))
        except Exception:
            continue

    if not approvals:
        return None

    # Retorna a mais recente
    approvals.sort(key=lambda x: x[0], reverse=True)
    return approvals[0][1]


def calculate_file_hash(file_path: str, cwd: str) -> Optional[str]:
    """Calcula o hash SHA-256 do arquivo normalizado (LF, sem espacos finais)."""
    full_path = Path(cwd) / file_path
    if not full_path.exists():
        return None

    try:
        import hashlib
        content = full_path.read_bytes()
        # Normalizar: LF, remover espacos em branco no fim das linhas
        normalized = b"\n".join(line.rstrip() for line in content.splitlines())
        return hashlib.sha256(normalized).hexdigest()
    except Exception:
        return None


def get_allowed_globs_from_plan(approval: Dict[str, Any]) -> List[str]:
    """Extrai a lista de globs permitidos do plano aprovado."""
    # O plano esta no campo 'documento' da aprovacao
    plan_path = approval.get("documento", "")
    if not plan_path:
        return []

    # Ler o plano e extrair os arquivos das tarefas
    full_plan_path = Path(plan_path)
    if not full_plan_path.is_absolute():
        # Assumir relativo ao cwd do projeto (pode precisar ajuste)
        full_plan_path = Path.cwd() / plan_path

    if not full_plan_path.exists():
        return []

    try:
        import yaml
        content = full_plan_path.read_text(encoding="utf-8")
        # Extrair YAML frontmatter
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                frontmatter = yaml.safe_load(parts[1])
                tarefas = frontmatter.get("tarefas", [])
                globs = []
                for tarefa in tarefas:
                    arquivos = tarefa.get("arquivos", [])
                    globs.extend(arquivos)
                return globs
    except Exception:
        pass

    return []


def path_matches_globs(file_path: str, globs: List[str]) -> bool:
    """Verifica se o caminho casa com algum dos globs permitidos."""
    import fnmatch
    for glob in globs:
        if fnmatch.fnmatch(file_path, glob) or fnmatch.fnmatch(file_path, f"*/{glob}"):
            return True
    return False


def main():
    # Ler JSON do stdin
    try:
        input_data = json.load(sys.stdin)
    except json.JSONDecodeError:
        print("❌ Guarda-escopo: JSON invalido na entrada", file=sys.stderr)
        sys.exit(2)

    tool_name = input_data.get("tool_name", "")
    tool_input = input_data.get("tool_input", {})
    cwd = input_data.get("cwd", os.getcwd())
    session_id = input_data.get("session_id", "")

    # So interceptar Edit e Write
    if tool_name not in ("Edit", "Write"):
        sys.exit(0)

    file_path = tool_input.get("file_path", "")
    if not file_path:
        sys.exit(0)

    # Converter para caminho relativo se for absoluto
    try:
        file_path = str(Path(file_path).relative_to(Path(cwd)))
    except ValueError:
        # Fora do cwd, passar
        sys.exit(0)

    # 1. Arquivos fora de app/ passam direto (a menos que sejam configs do projeto)
    if not file_path.startswith("app/"):
        # Verificar se e um arquivo de configuracao do proprio projeto Trama
        if is_always_allowed(file_path):
            sys.exit(0)
        # Fora de app/ e nao e config conhecido - permitir (pode ser doc, test, etc)
        sys.exit(0)

    # 2. Descobrir a tarefa pela branch atual
    branch = get_current_branch(cwd)
    if not branch:
        print("❌ Guarda-escopo: Nao foi possivel determinar a branch atual.", file=sys.stderr)
        sys.exit(2)

    task_id = extract_task_id_from_branch(branch)
    if not task_id:
        print(f"❌ Guarda-escopo: Branch '{branch}' nao segue o padrao de tarefa (ex: t-003-2-nome).", file=sys.stderr)
        print("   Crie a branch da tarefa antes de editar codigo em app/.", file=sys.stderr)
        sys.exit(2)

    # 3. Procurar a aprovacao do plano
    approval = find_plan_approval(task_id, cwd)
    if not approval:
        print(f"❌ Guarda-escopo: Nenhuma aprovacao de plano encontrada para a tarefa {task_id}.", file=sys.stderr)
        print(f"   Aprove o plano com: /trama-aprovar plano docs/plans/XXX-slug.md", file=sys.stderr)
        sys.exit(2)

    # Verificar hash do plano (se mudou, aprovacao invalida)
    plan_path = approval.get("documento", "")
    if plan_path:
        full_plan_path = Path(cwd) / plan_path
        if full_plan_path.exists():
            import hashlib
            content = full_plan_path.read_bytes()
            normalized = b"\n".join(line.rstrip() for line in content.splitlines())
            current_hash = hashlib.sha256(normalized).hexdigest()
            approved_hash = approval.get("sha256", "")
            if current_hash != approved_hash:
                print(f"❌ Guarda-escopo: O plano foi modificado apos a aprovacao (hash nao confere).", file=sys.stderr)
                print(f"   Reaprove o plano com: /trama-aprovar plano {plan_path}", file=sys.stderr)
                sys.exit(2)

    # 4. Obter globs permitidos do plano
    allowed_globs = get_allowed_globs_from_plan(approval)
    if not allowed_globs:
        print(f"❌ Guarda-escopo: Plano aprovado nao contem lista de arquivos (campo 'arquivos' nas tarefas).", file=sys.stderr)
        sys.exit(2)

    # 5. Verificar se o arquivo esta no escopo
    if path_matches_globs(file_path, allowed_globs):
        sys.exit(0)  # Permitido
    else:
        # Bloquear listando arquivos permitidos
        print(f"❌ Guarda-escopo: Edicao bloqueada para '{file_path}'.", file=sys.stderr)
        print(f"   Tarefa: {task_id}", file=sys.stderr)
        print(f"   Arquivos permitidos no plano:", file=sys.stderr)
        for glob in sorted(set(allowed_globs)):
            print(f"     - {glob}", file=sys.stderr)
        print(f"   Para editar este arquivo, atualize o plano e reaprove com /trama-aprovar.", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()