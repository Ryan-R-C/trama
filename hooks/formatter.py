#!/usr/bin/env python3
"""Hook: Formatador (PostToolUse para Edit|Write).

Este hook formata automaticamente arquivos apos edicao:
- Python: ruff format + ruff check --fix
- TypeScript/JavaScript: prettier --write

Ele NAO bloqueia - apenas formata e avisa se houver erro.
Entrada: JSON via stdin com tool_name, tool_input, cwd, session_id.
Saida: exit code 0 (sempre).
"""

import json
import os
import subprocess
import sys
from pathlib import Path

from _project import project_root, real_path


def run_command(cmd: list, cwd: str, file_path: str) -> tuple[int, str, str]:
    """Executa comando e retorna (exit_code, stdout, stderr)."""
    try:
        result = subprocess.run(cmd, check=False, 
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=30,
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", f"Timeout executando {' '.join(cmd)}"
    except Exception as e:
        return -1, "", str(e)


def format_python(file_path: str, cwd: str) -> bool:
    """Formata arquivo Python com ruff."""
    full_path = Path(cwd) / file_path
    if not full_path.exists():
        return True

    # ruff format
    code, _, err = run_command(["uv", "run", "ruff", "format", str(full_path)], cwd, file_path)
    if code != 0:
        print(f"⚠️  Formatador: ruff format falhou em {file_path}: {err}", file=sys.stderr)
        return False

    # ruff check --fix
    code, _, err = run_command(["uv", "run", "ruff", "check", "--fix", str(full_path)], cwd, file_path)
    if code != 0:
        print(f"⚠️  Formatador: ruff check --fix falhou em {file_path}: {err}", file=sys.stderr)
        return False

    return True


def format_typescript(file_path: str, cwd: str) -> bool:
    """Formata arquivo TypeScript/JavaScript com prettier."""
    full_path = Path(cwd) / file_path
    if not full_path.exists():
        return True

    # Verificar se prettier esta disponivel
    code, _, _ = run_command(["npx", "--version"], cwd, file_path)
    if code != 0:
        # npx nao disponivel, tentar prettier direto
        code, _, _ = run_command(["prettier", "--version"], cwd, file_path)
        if code != 0:
            return True  # prettier nao instalado, pular

    cmd = ["npx", "prettier", "--write", str(full_path)]
    code, _, err = run_command(cmd, cwd, file_path)
    if code != 0:
        print(f"⚠️  Formatador: prettier falhou em {file_path}: {err}", file=sys.stderr)
        return False

    return True


def main():
    # Ler JSON do stdin
    try:
        input_data = json.load(sys.stdin)
    except json.JSONDecodeError:
        # JSON invalido, nao bloquear
        sys.exit(0)

    tool_name = input_data.get("tool_name", "")
    tool_input = input_data.get("tool_input", {})

    # So processar Edit e Write
    if tool_name not in ("Edit", "Write"):
        sys.exit(0)

    file_path = tool_input.get("file_path", "")
    if not file_path:
        sys.exit(0)

    root = project_root(input_data, file_path)
    if root is None:
        sys.exit(0)  # not a Trama project: the plugin stays out of the way
    cwd = str(root)

    # Converter para caminho relativo
    try:
        file_path = str(real_path(file_path).relative_to(root))
    except ValueError:
        sys.exit(0)

    # Determinar formatador pela extensao
    ext = Path(file_path).suffix.lower()

    if ext == ".py":
        format_python(file_path, cwd)
    elif ext in (".ts", ".tsx", ".js", ".jsx", ".json", ".css", ".scss", ".html", ".md", ".yaml", ".yml"):
        format_typescript(file_path, cwd)

    # Sempre sair com 0 (nao bloquear)
    sys.exit(0)


if __name__ == "__main__":
    main()