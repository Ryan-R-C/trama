#!/usr/bin/env python3
"""T-15: secrets guard hook + pre-commit template with gitleaks.

Roadmap criteria: reading ``.env``, ``*.pem`` or SSH keys blocked;
gitleaks blocks commits; extra patterns in ``.trama/segredos.txt``;
``.env.example`` allowed; Edit/Write in ``.trama/approvals/`` and Bash with
``trama approve`` blocked.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
HOOK = ROOT / ".trama" / "hooks" / "secrets_guard.py"
SETTINGS = ROOT / ".claude" / "settings.json"
TEMPLATES_DIR = ROOT / "templates"


def _run_hook(
    payload: dict, cwd: Path | None = None
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=str(cwd or ROOT),
        timeout=30,
        check=False,
    )


def _read_payload(file_path: str, cwd: str = "/project") -> dict:
    return {
        "tool_name": "Read",
        "tool_input": {"file_path": file_path},
        "cwd": cwd,
        "session_id": "test",
    }


def _bash_payload(command: str, cwd: str = "/project") -> dict:
    return {
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "cwd": cwd,
        "session_id": "test",
    }


def test_hook_blocks_env_pem_and_ssh_keys() -> None:
    for path in (
        "/project/.env",
        "/project/.env.local",
        "/project/certs/server.pem",
        "/project/secrets/api.json",
        "/project/.ssh/id_rsa",
        "/project/.aws/credentials",
    ):
        result = _run_hook(_read_payload(path))
        assert result.returncode == 2, f"{path} should block: {result.stderr}"
        assert "Secrets Guard" in result.stderr


def test_hook_allows_env_example_and_normal_files() -> None:
    for path in (
        "/project/.env.example",
        "/project/app/main.py",
        "/project/docs/spec/001.md",
    ):
        result = _run_hook(_read_payload(path))
        assert result.returncode == 0, f"{path} should pass: {result.stderr}"


def test_hook_blocks_approvals_write_and_bash_approve() -> None:
    write = _run_hook(
        {
            "tool_name": "Write",
            "tool_input": {
                "file_path": "/project/.trama/approvals/plan-001-2026-01-01.json"
            },
            "cwd": "/project",
            "session_id": "test",
        }
    )
    assert write.returncode == 2
    bash = _run_hook(_bash_payload("uv run trama approve plan docs/plans/001-test.md"))
    assert bash.returncode == 2
    assert "trama approve" in bash.stderr or "approve" in bash.stderr.lower()


def test_hook_blocks_bash_citing_env(tmp_path: Path) -> None:
    (tmp_path / ".trama").mkdir(parents=True, exist_ok=True)
    (tmp_path / ".trama" / "secrets.txt").write_text("", encoding="utf-8")
    for command in (
        "cat .env",
        "cp .env .env.bak",
        "grep SECRET .env.production",
    ):
        result = _run_hook(_bash_payload(command, cwd=str(tmp_path)), cwd=tmp_path)
        assert result.returncode == 2, f"Bash should block: {command}"


def test_hook_honors_extra_patterns_from_secrets_txt(tmp_path: Path) -> None:
    (tmp_path / ".trama").mkdir(parents=True, exist_ok=True)
    (tmp_path / ".trama" / "secrets.txt").write_text(
        "# extra project patterns\ninternal-token\\.txt$\n", encoding="utf-8"
    )
    result = _run_hook(
        _read_payload(str(tmp_path / "internal-token.txt"), cwd=str(tmp_path)),
        cwd=tmp_path,
    )
    assert result.returncode == 2
    assert "internal-token" in result.stderr or "secrets" in result.stderr.lower()


def test_precommit_template_exists_and_calls_gitleaks() -> None:
    template = TEMPLATES_DIR / "pre-commit-config.yaml"
    assert template.is_file(), "templates/pre-commit-config.yaml missing"
    data = yaml.safe_load(template.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    repos = data.get("repos", [])
    assert repos, "pre-commit has no repos"
    dumped = json.dumps(data).lower()
    assert "gitleaks" in dumped


def test_settings_registers_secrets_hook() -> None:
    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    hooks = settings.get("hooks", {})
    pre = hooks.get("PreToolUse", [])
    assert pre, "settings has no PreToolUse"
    entries = [entry for entry in pre if "secrets_guard.py" in json.dumps(entry)]
    assert entries, "secrets_guard.py not registered in hooks"
    matchers = " ".join(entry.get("matcher", "") for entry in entries)
    for tool in ("Read", "Edit", "Write", "Bash"):
        assert tool in matchers, f"secrets_guard matcher missing {tool}: {matchers}"


def test_hook_blocks_when_payload_is_not_json() -> None:
    result = subprocess.run(
        [sys.executable, str(HOOK)],
        input="not-json",
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 2
