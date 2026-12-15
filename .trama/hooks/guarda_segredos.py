#!/usr/bin/env python3
"""Hook: Guarda-segredos (PreToolUse para Read|Edit|Write|Bash) — T-15.

Impede leitura/escrita de arquivos sensíveis (``.env``, ``*.pem``,
chaves SSH, ``secrets/``), de ``.trama/approvals/`` (aprovação só pela
skill ou pelo terminal do humano) e comandos Bash que citem segredos
ou ``trama approve``. Padrões extras do projeto vivem em
``.trama/segredos.txt`` (um regex por linha; ``#`` começa comentário).

Somente biblioteca padrão (hooks rodam em < 200 ms).

Entrada: JSON via stdin (tool_name, tool_input, cwd, session_id).
Saída: exit 0 (permitir), 2 (bloquear com mensagem no stderr).
Exceção inesperada também sai com 2: sem conseguir decidir, bloqueia.
"""

import json
import os
import re
import sys
from pathlib import Path

# Padrões de caminho sempre bloqueados (regex, sem case-sensitive).
BLOCKED_PATH_PATTERNS = [
    r"\.env(\..*)?$",  # .env, .env.local, .env.production, ...
    r".*\.pem$",
    r".*\.key$",
    r".*\.crt$",
    r"id_rsa(\.pub)?$",
    r"id_ed25519(\.pub)?$",
    r"id_ecdsa(\.pub)?$",
    r"secrets/",
    r"\.aws/credentials$",
    r"\.ssh/",
    r"\.trama/approvals/",
]

# Exceções liberadas (exemplos versionáveis).
ALLOWED_PATH_PATTERNS = [
    r"\.env\.example$",
    r"\.env\.sample$",
    r"\.env\.template$",
]

# Nomes de arquivo .env liberados — removidos do comando antes de
# testar o Bash, para "cat .env.example" passar e "cat .env" não.
ALLOWED_ENV_NAMES = (".env.example", ".env.sample", ".env.template")

# Trechos que, citados num comando Bash, significam acesso a segredo.
BLOCKED_BASH_TOKENS = [
    r"\.env\b",
    r"\.env\.",
    r"\.pem\b",
    r"\.key\b",
    r"id_rsa\b",
    r"id_ed25519\b",
    r"secrets/",
    r"\.aws/credentials\b",
]

APPROVE_PATTERN = r"\btrama\s+approve\b"


def load_extra_patterns(cwd: str) -> list[str]:
    """Regexes extras de ``.trama/segredos.txt`` (ignora vazios/comentários)."""
    path = Path(cwd) / ".trama" / "segredos.txt"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    patterns = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            patterns.append(stripped)
    return patterns


def first_match(text: str, patterns: list[str]) -> str | None:
    for pattern in patterns:
        try:
            if re.search(pattern, text, re.IGNORECASE):
                return pattern
        except re.error:
            continue
    return None


def is_allowed_path(path: str) -> bool:
    return first_match(path, ALLOWED_PATH_PATTERNS) is not None


def blocked_reason_for_path(file_path: str, extra_patterns: list[str]) -> str | None:
    """Motivo do bloqueio do caminho, ou None se pode passar."""
    normalized = file_path.replace("\\", "/")
    if is_allowed_path(normalized):
        return None
    pattern = first_match(normalized, BLOCKED_PATH_PATTERNS)
    if pattern:
        return pattern
    return first_match(normalized, extra_patterns)


def blocked_reason_for_bash(command: str, extra_patterns: list[str]) -> str | None:
    """Motivo do bloqueio do comando Bash, ou None se pode passar."""
    if re.search(APPROVE_PATTERN, command, re.IGNORECASE):
        return "trama approve"
    cleaned = command
    for name in ALLOWED_ENV_NAMES:
        cleaned = cleaned.replace(name, "")
    pattern = first_match(cleaned, BLOCKED_BASH_TOKENS)
    if pattern:
        return pattern
    return first_match(cleaned, extra_patterns)


def block(message_lines: list[str]) -> None:
    for line in message_lines:
        print(line, file=sys.stderr)
    sys.exit(2)


def main() -> None:
    try:
        input_data = json.load(sys.stdin)
    except json.JSONDecodeError:
        block(["❌ Guarda-segredos: JSON inválido na entrada"])

    tool_name = input_data.get("tool_name", "")
    tool_input = input_data.get("tool_input", {}) or {}
    cwd = input_data.get("cwd", os.getcwd())
    extra_patterns = load_extra_patterns(cwd)

    if tool_name in ("Read", "Edit", "Write"):
        file_path = tool_input.get("file_path", "")
        if file_path:
            reason = blocked_reason_for_path(file_path, extra_patterns)
            if reason:
                block(
                    [
                        f"❌ Guarda-segredos: acesso bloqueado a arquivo sensível: {file_path}",
                        f"   Padrão que casou: {reason}",
                        "   Arquivos .env, chaves, segredos e aprovações não podem ser"
                        " lidos/editados diretamente.",
                        "   Use .env.example para exemplos e /trama-aprovar para aprovações.",
                    ]
                )
    elif tool_name == "Bash":
        command = tool_input.get("command", "")
        if command:
            reason = blocked_reason_for_bash(command, extra_patterns)
            if reason:
                block(
                    [
                        f"❌ Guarda-segredos: comando bloqueado ({reason}): {command}",
                        "   Comandos que acessam segredos ou aprovam direto não são permitidos.",
                        "   Aprovação é só pela skill /trama-aprovar ou pelo seu terminal.",
                    ]
                )

    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # sem conseguir decidir, bloqueia
        print(f"❌ Guarda-segredos: erro inesperado ({exc}); bloqueando por segurança.", file=sys.stderr)
        sys.exit(2)
