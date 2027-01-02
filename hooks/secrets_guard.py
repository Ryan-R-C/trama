#!/usr/bin/env python3
"""Secrets Guard hook (PreToolUse for Read|Edit|Write|Bash) — T-15.

Prevents reading/writing of sensitive files (``.env``, ``*.pem``,
SSH keys, ``secrets/``), ``.trama/approvals/`` (approval only via skill
or human terminal), and Bash commands citing secrets or ``trama approve``.
Extra project patterns live in ``.trama/secrets.txt`` (one regex per line;
``#`` starts a comment).

Uses only standard library (hooks run in < 200ms).

Input: JSON via stdin (tool_name, tool_input, cwd, session_id).
Output: exit 0 (allow), 2 (block with message in stderr).
Unexpected exception also exits with 2: when unable to decide, blocks.
"""

import json
import os
import re
import sys
from pathlib import Path

try:
    from _project import project_root
except Exception as exc:  # nosec BLE001  # cannot decide, blocks (RN-706)
    print(f"❌ Secrets Guard: cannot load its helper ({exc}); blocking.", file=sys.stderr)
    sys.exit(2)

# Blocked path patterns (regex, case-insensitive).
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

# Allowed path patterns (versioned examples).
ALLOWED_PATH_PATTERNS = [
    r"\.env\.example$",
    r"\.env\.sample$",
    r"\.env\.template$",
]

# Allowed .env filenames — removed from command before
# testing Bash, so "cat .env.example" passes and "cat .env" doesn't.
ALLOWED_ENV_NAMES = (".env.example", ".env.sample", ".env.template")

# Shell fragments that, in a Bash command, mean secret access.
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


LEGACY_PATTERNS_FILE = "segredos.txt"  # scaffolds made before 0.1.16


def load_extra_patterns(cwd: str) -> list[str]:
    """Extra regexes from ``.trama/secrets.txt`` (RN-703), ignoring empty/comments.

    A scaffold made from the template before 0.1.16 has ``.trama/segredos.txt``
    instead; its patterns are read too, so renaming the file loses nothing.
    """
    patterns = []
    for name in ("secrets.txt", LEGACY_PATTERNS_FILE):
        path = Path(cwd) / ".trama" / name
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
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
    """Reason for path block, or None if allowed."""
    normalized = file_path.replace("\\", "/")
    if is_allowed_path(normalized):
        return None
    pattern = first_match(normalized, BLOCKED_PATH_PATTERNS)
    if pattern:
        return pattern
    return first_match(normalized, extra_patterns)


def blocked_reason_for_bash(command: str, extra_patterns: list[str]) -> str | None:
    """Reason for Bash command block, or None if allowed."""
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
        block(["❌ Secrets Guard: invalid JSON input"])

    tool_name = input_data.get("tool_name", "")
    tool_input = input_data.get("tool_input", {}) or {}
    target = tool_input.get("file_path", "") if tool_name in ("Read", "Edit", "Write") else ""
    root = project_root(input_data, target or None)
    if root is None:
        sys.exit(0)  # not a Trama project: the plugin stays out of the way
    cwd = str(root)
    extra_patterns = load_extra_patterns(cwd)

    if tool_name in ("Read", "Edit", "Write"):
        file_path = tool_input.get("file_path", "")
        if file_path:
            reason = blocked_reason_for_path(file_path, extra_patterns)
            if reason:
                block(
                    [
                        f"❌ Secrets Guard: blocked access to sensitive file: {file_path}",
                        f"   Matching pattern: {reason}",
                        ("   Files .env, keys, secrets and approvals cannot be "
                        "read or written directly."),
                        "   Use .env.example for examples; approvals are typed by the human in their own terminal.",
                    ]
                )
    elif tool_name == "Bash":
        command = tool_input.get("command", "")
        if command:
            reason = blocked_reason_for_bash(command, extra_patterns)
            if reason:
                block(
                    [
                        f"❌ Secrets Guard: blocked command (pattern: {reason}): {command}",
                        "   Commands accessing secrets or direct approval are not allowed.",
                        "   Approval is typed by the human in their own terminal (RN-503).",
                    ]
                )

    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # nosec BLE001  # cannot decide, blocks
        print(f"❌ Secrets Guard: unexpected error ({exc}); blocking for security.", file=sys.stderr)
        sys.exit(2)