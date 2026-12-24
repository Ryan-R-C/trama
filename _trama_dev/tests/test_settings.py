"""Checks on the Claude Code settings and .gitignore of the template (T-03, T-50)."""

import json
import re
from pathlib import Path
from typing import Any

from trama.plugin_declaration import MARKETPLACE_REPO, declaration

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = ROOT / ".claude" / "settings.json"
GITIGNORE = ROOT / ".gitignore"


def _settings() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(SETTINGS.read_text(encoding="utf-8"))
    return data


def _rules(kind: str) -> list[str]:
    rules: list[str] = _settings()["permissions"][kind]
    return rules


def test_rn509_settings_deny_approval_edits_and_trama_approve() -> None:
    deny = _rules("deny")
    assert "Edit(/.trama/approvals/**)" in deny
    assert "Bash(*trama approve*)" in deny


def test_rn509_settings_deny_list_is_exact() -> None:
    """Any change to what is denied has to show up here."""
    assert _rules("deny") == [
        "Read(.env)",
        "Read(.env.*)",
        "Read(!.env.example)",
        "Read(secrets/**)",
        "Read(**/*.pem)",
        "Read(**/*.key)",
        "Read(**/id_rsa*)",
        "Read(**/id_ecdsa*)",
        "Read(**/id_ed25519*)",
        "Edit(/.trama/approvals/**)",
        "Bash(*trama approve*)",
        "Bash(curl *)",
        "Bash(wget *)",
    ]


def test_rn909_template_declares_the_marketplace_and_enables_the_plugin() -> None:
    settings = _settings()
    wanted = declaration()
    assert {key: settings.get(key) for key in wanted} == wanted


def test_rn912_cli_install_source_matches_the_marketplace_repo() -> None:
    hook = (ROOT / "hooks" / "session-start").read_text(encoding="utf-8")
    found = re.search(
        r'^CLI_SOURCE = "git\+https://github\.com/([^#@"]+)', hook, re.MULTILINE
    )
    assert found, "CLI_SOURCE not found in hooks/session-start"
    assert found.group(1) == MARKETPLACE_REPO


def test_rn703_settings_deny_secret_reads() -> None:
    deny = _rules("deny")
    for rule in (
        "Read(.env)",
        "Read(.env.*)",
        "Read(secrets/**)",
        "Read(**/*.pem)",
        "Read(**/*.key)",
        "Read(**/id_rsa*)",
        "Read(**/id_ecdsa*)",
        "Read(**/id_ed25519*)",
    ):
        assert rule in deny, rule
    # A "!" carve-out only reopens paths matched by rules listed before it.
    carve_out = deny.index("Read(!.env.example)")
    assert deny.index("Read(.env)") < carve_out
    assert deny.index("Read(.env.*)") < carve_out


def test_rn707_sandbox_on_without_unsandboxed_commands() -> None:
    sandbox = _settings()["sandbox"]
    assert sandbox["enabled"] is True
    assert sandbox["failIfUnavailable"] is True
    assert sandbox["allowUnsandboxedCommands"] is False


def test_rn707_network_only_github_and_pypi() -> None:
    network = _settings()["sandbox"]["network"]
    assert network["strictAllowlist"] is True
    assert set(network["allowedDomains"]) == {
        "github.com",
        "api.github.com",
        "*.githubusercontent.com",
        "pypi.org",
        "files.pythonhosted.org",
    }


def test_git_push_asks() -> None:
    ask = _rules("ask")
    assert "Bash(git push*)" in ask
    assert "Bash(gh pr create*)" in ask
    assert "Bash(gh pr merge*)" in ask


def test_gitignore_covers_env_and_secrets() -> None:
    lines = GITIGNORE.read_text(encoding="utf-8").splitlines()
    for entry in (
        ".env",
        ".env.*",
        "!.env.example",
        "secrets/",
        "*.pem",
        "*.key",
        ".claude/settings.local.json",
        "app/",
    ):
        assert entry in lines, entry
