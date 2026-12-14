#!/usr/bin/env python3
"""Hook: Guarda-segredos (PreToolUse para Read|Edit|Write|Bash).

Este hook impede leitura/escrita de arquivos sensiveis e comandos perigosos.
Ele e invocado pelo sandbox do Claude Code via .claude/settings.json.

Entrada: JSON via stdin com tool_name, tool_input, cwd, session_id.
Saida: exit code 0 (permitir), 2 (bloquear com mensagem no stderr).
"""

import json
import os
import re
import sys
from pathlib import Path


# Padroes de arquivos/paths que sao SEMPRE bloqueados
BLOCKED_PATH_PATTERNS = [
    r"\.env(\..*)?$",           # .env, .env.local, .env.production, etc
    r"\.env$",                  # .env exato
    r".*\.pem$",                # chaves PEM
    r".*id_rsa(\.pub)?$",       # chaves SSH
    r".*id_ed25519(\.pub)?$",   # chaves SSH ed25519
    r"secrets/.*",              # pasta secrets/
    r"\.trama/approvals/.*",    # aprovacoes (so via skill/trama approve)
    r"\.aws/credentials",       # AWS credentials
    r"\.ssh/.*",                # pasta SSH
    r".*\.key$",                # arquivos .key
    r".*\.crt$",                # certificados
]

# Padroes de arquivos que SAO permitidos (excecoes)
ALLOWED_PATH_PATTERNS = [
    r"\.env\.example$",         # .env.example permitido
    r"\.env\.sample$",          # .env.sample permitido
    r"\.env\.template$",        # .env.template permitido
]

# Padroes de comandos Bash perigosos
BLOCKED_BASH_PATTERNS = [
    r"trama\s+approve\s",       # trama approve so via skill
    r"cat\s+.*\.env",           # cat .env
    r"echo\s+.*>\s*\.env",      # escrever .env
    r"cp\s+.*\.env",            # copiar .env
    r"mv\s+.*\.env",            # mover .env
]


def is_blocked_path(file_path: str) -> bool:
    """Verifica se o caminho esta na lista de bloqueados."""
    # Normalizar: remover diretorio base se presente
    path = file_path
    if path.startswith("/"):
        path = path.lstrip("/")

    # Verificar excecoes primeiro
    for pattern in ALLOWED_PATH_PATTERNS:
        if re.search(pattern, path, re.IGNORECASE):
            return False

    # Verificar padroes bloqueados
    for pattern in BLOCKED_PATH_PATTERNS:
        if re.search(pattern, path, re.IGNORECASE):
            return True

    return False


def is_blocked_bash(command: str) -> bool:
    """Verifica se o comando Bash esta na lista de bloqueados."""
    for pattern in BLOCKED_BASH_PATTERNS:
        if re.search(pattern, command, re.IGNORECASE):
            return True
    return False


def main():
    # Ler JSON do stdin
    try:
        input_data = json.load(sys.stdin)
    except json.JSONDecodeError:
        print("❌ Guarda-segredos: JSON invalido na entrada", file=sys.stderr)
        sys.exit(2)

    tool_name = input_data.get("tool_name", "")
    tool_input = input_data.get("tool_input", {})

    # Read, Edit, Write: verificar file_path
    if tool_name in ("Read", "Edit", "Write"):
        file_path = tool_input.get("file_path", "")
        if file_path and is_blocked_path(file_path):
            print(f"❌ Guarda-segredos: Acesso bloqueado a arquivo sensivel: {file_path}", file=sys.stderr)
            print("   Arquivos .env, chaves, segredos e aprovacoes nao podem ser lidos/editados diretamente.", file=sys.stderr)
            print("   Use .env.example para exemplos e /trama-aprovar para aprovacoes.", file=sys.stderr)
            sys.exit(2)

    # Bash: verificar comando
    elif tool_name == "Bash":
        command = tool_input.get("command", "")
        if command and is_blocked_bash(command):
            print(f"❌ Guarda-segredos: Comando bloqueado: {command}", file=sys.stderr)
            print("   Comandos que acessam segredos ou aprovacoes nao sao permitidos.", file=sys.stderr)
            sys.exit(2)

    # Permitir
    sys.exit(0)


if __name__ == "__main__":
    main()