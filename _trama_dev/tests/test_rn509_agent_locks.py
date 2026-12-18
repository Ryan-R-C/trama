"""RN-509: an agent never approves.

Agents started by `trama agent` run with TRAMA_AGENT=1, never receive an
approval skill, and no skill other than trama-aprovar pre-allows
`trama approve`.
"""

from __future__ import annotations

import os
import re
import stat
from pathlib import Path

import pytest
from click.testing import CliRunner
from trama.cli import agent_cmd, main

SKILLS_DIR = Path(__file__).resolve().parents[2] / "tools/trama/src/trama/skills"


@pytest.fixture
def fake_hermes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A `hermes` on PATH that records its arguments and TRAMA_AGENT."""
    record = tmp_path / "hermes-call.txt"
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    script = bin_dir / "hermes"
    script.write_text(
        "#!/bin/sh\n"
        f'printf "TRAMA_AGENT=%s\\nARGS=%s\\n" "$TRAMA_AGENT" "$*" > "{record}"\n'
    )
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.delenv("TRAMA_AGENT", raising=False)
    return record


def test_rn509_spawned_agent_runs_with_trama_agent(fake_hermes: Path) -> None:
    result = CliRunner().invoke(agent_cmd, ["spawn", "do something"])
    assert result.exit_code == 0, result.output
    assert "TRAMA_AGENT=1" in fake_hermes.read_text()


@pytest.mark.parametrize("command", [["spawn"], ["multi", "-n", "1"]])
@pytest.mark.parametrize("skill", ["trama-aprovar", "TRAMA-APROVAR"])
def test_rn509_agent_never_gets_approval_skill(
    fake_hermes: Path, command: list[str], skill: str
) -> None:
    result = CliRunner().invoke(agent_cmd, [*command, "x", "--skill", skill])
    assert result.exit_code == 1
    assert "RN-509" in result.output
    assert not fake_hermes.exists()


def test_rn509_worktree_agent_never_gets_approval_skill(
    fake_hermes: Path, tmp_path: Path
) -> None:
    result = CliRunner().invoke(
        agent_cmd, ["worktree", "x", str(tmp_path), "--skill", "trama-aprovar"]
    )
    assert result.exit_code == 1
    assert not fake_hermes.exists()


def test_rn509_agent_skills_list_has_no_approval_skill() -> None:
    result = CliRunner().invoke(agent_cmd, ["skills"])
    assert result.exit_code == 0
    assert "trama-aprovar" not in result.output


def test_rn509_approve_refuses_agent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    doc = tmp_path / "plan.md"
    doc.write_text("# plan\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TRAMA_AGENT", "1")
    result = CliRunner().invoke(main, ["approve", "plan", str(doc), "--by", "x"])
    assert result.exit_code == 1
    assert not (tmp_path / ".trama" / "approvals").exists()


def test_rn509_only_approval_skill_allows_trama_approve() -> None:
    approve = re.compile(r"trama (approve\b|\*)")
    for skill in sorted(SKILLS_DIR.glob("*/SKILL.md")):
        header = next(
            (
                line
                for line in skill.read_text().splitlines()
                if line.startswith("allowed-tools:")
            ),
            "",
        )
        if skill.parent.name == "trama_aprovar":
            continue
        assert not approve.search(header), f"{skill.parent.name}: {header}"
