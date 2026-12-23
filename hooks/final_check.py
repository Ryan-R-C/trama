#!/usr/bin/env python3
"""Hook: Checar no fim (Stop hook).

Este hook roda 'make check' ao final de cada turno.
Se houver falhas, bloqueia o fim do turno (exit 2) ate 3 tentativas.
Na 4a falha seguida, permite sair com aviso.

Entrada: JSON via stdin com session_id, cwd, etc.
Saida: exit code 0 (ok), 2 (bloquear turno com mensagem no stderr).
"""

import json
import os
import subprocess
import sys
from pathlib import Path

from _project import project_root


def get_tentativas_file(session_id: str, cwd: str) -> Path:
    """Retorna o caminho do arquivo de contagem de tentativas."""
    tmp_dir = Path(cwd) / ".trama" / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    # Sanitizar session_id para nome de arquivo seguro
    safe_id = "".join(c if c.isalnum() or c in "-_" else "_" for c in session_id)
    return tmp_dir / f"checar_fim_{safe_id}.txt"


def read_tentativas(session_id: str, cwd: str) -> int:
    """Le o numero de tentativas falhas consecutivas."""
    file = get_tentativas_file(session_id, cwd)
    if not file.exists():
        return 0
    try:
        return int(file.read_text().strip())
    except Exception:  # nosec BLE001
        return 0


def write_tentativas(session_id: str, count: int, cwd: str) -> None:
    """Escreve o numero de tentativas."""
    file = get_tentativas_file(session_id, cwd)
    file.write_text(str(count))


def has_changes(cwd: str) -> bool:
    """Verifica se ha mudancas desde o ultimo commit."""
    try:
        result = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=cwd,
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
        return bool(result.stdout.strip())
    except Exception:  # nosec BLE001
        return True  # Se nao conseguir verificar, assumir que ha mudancas


def run_make_check(cwd: str) -> tuple[int, str]:
    """Roda make check e retorna (exit_code, output)."""
    try:
        result = subprocess.run(
            ["make", "check"],
            check=False,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=300,
        )
        output = result.stdout
        if result.stderr:
            output += "\n" + result.stderr
        return result.returncode, output
    except subprocess.TimeoutExpired:
        return -1, "Timeout: make check excedeu 5 minutos"
    except Exception as e:  # nosec BLE001
        return -1, f"Erro ao executar make check: {e}"


def main():
    # Ler JSON do stdin
    try:
        input_data = json.load(sys.stdin)
    except json.JSONDecodeError:
        # JSON invalido, nao bloquear
        sys.exit(0)

    session_id = input_data.get("session_id", "")
    root = project_root(input_data)
    if root is None:
        sys.exit(0)  # not a Trama project: the plugin stays out of the way
    cwd = str(root)

    if not session_id:
        sys.exit(0)

    # 1. Se nada mudou desde o ultimo commit, sair com 0
    if not has_changes(cwd):
        # Resetar contador de tentativas
        write_tentativas(session_id, 0, cwd)
        sys.exit(0)

    # 2. Rodar make check
    exit_code, output = run_make_check(cwd)

    if exit_code == 0:
        # Verde - resetar contador e sair
        write_tentativas(session_id, 0, cwd)
        sys.exit(0)

    # 3. Vermelho - incrementar contador
    tentativas = read_tentativas(session_id, cwd) + 1
    write_tentativas(session_id, tentativas, cwd)

    # Mostrar ultimas 40 linhas de falha
    lines = output.strip().split("\n")
    last_lines = lines[-40:] if len(lines) > 40 else lines

    print("❌ Checar-no-fim: 'make check' falhou.", file=sys.stderr)
    print(f"   Tentativa {tentativas}/3", file=sys.stderr)
    print("   --- Ultimas linhas do erro ---", file=sys.stderr)
    for line in last_lines:
        print(f"   {line}", file=sys.stderr)
    print("   -------------------------------", file=sys.stderr)

    if tentativas >= 3:
        # 4a falha - permitir sair mas avisar
        print("⚠️  Checks ainda falhando depois de 3 tentativas; preciso de voce.", file=sys.stderr)
        # Resetar para nao acumular
        write_tentativas(session_id, 0, cwd)
        sys.exit(0)

    # Bloquear fim do turno
    sys.exit(2)


if __name__ == "__main__":
    main()