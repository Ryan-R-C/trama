"""RN-509: an agent never approves.

Agents started by `trama agent` run with TRAMA_AGENT=1, never receive an
approval skill, and no skill other than trama-aprovar pre-allows
`trama approve`.
"""

from __future__ import annotations

import os
import re
import stat
import types
from pathlib import Path
from typing import ClassVar

import pytest
from click.testing import CliRunner
from trama.cli import agent_cmd, main

SKILLS_DIR = Path(__file__).resolve().parents[2] / "skills"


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


APPROVAL_SKILL_SPELLINGS = [
    "trama-aprovar",
    "TRAMA-APROVAR",
    "trama_aprovar",
    "aprovar",
    "trama-approve",
    "approve",
    "trama-agent:approve",
    "/trama-agent:approve",
    "trama-quadro,trama-aprovar",
    "trama-quadro, trama-approve",
    "trama-quadro trama_aprovar",
    "trama-approver",
    "trama-agent:approvals",
    "aprova",
    "trama.approve",
    "trama-aprovação",
]


@pytest.mark.parametrize("command", [["spawn"], ["multi", "-n", "1"]])
@pytest.mark.parametrize("skill", APPROVAL_SKILL_SPELLINGS)
def test_rn509_agent_never_gets_approval_skill(
    fake_hermes: Path, command: list[str], skill: str
) -> None:
    result = CliRunner().invoke(agent_cmd, [*command, "x", "--skill", skill])
    assert result.exit_code == 1
    assert "RN-509" in result.output
    assert not fake_hermes.exists()


@pytest.mark.parametrize("skill", APPROVAL_SKILL_SPELLINGS)
def test_rn509_worktree_agent_never_gets_approval_skill(
    fake_hermes: Path, tmp_path: Path, skill: str
) -> None:
    result = CliRunner().invoke(
        agent_cmd, ["worktree", "x", str(tmp_path), "--skill", skill]
    )
    assert result.exit_code == 1
    assert not fake_hermes.exists()


@pytest.mark.parametrize(
    "skill", ["trama-quadro", "trama-agent:board", "plan", "trama-aprovisionar"]
)
def test_rn509_other_skills_still_reach_the_agent(
    fake_hermes: Path, skill: str
) -> None:
    result = CliRunner().invoke(agent_cmd, ["spawn", "x", "--skill", skill])
    assert result.exit_code == 0, result.output
    assert f"--skill {skill}" in fake_hermes.read_text()


class _PopenSpy:
    """Keeps the env given to each `hermes` process; other commands run."""

    envs: ClassVar[list[dict[str, str]]] = []


@pytest.fixture
def popen_spy(monkeypatch: pytest.MonkeyPatch) -> type[_PopenSpy]:
    import subprocess

    real_popen = subprocess.Popen

    def spy(cmd: list[str], *args: object, **kwargs: object) -> object:
        if cmd and cmd[0] == "hermes":
            env = kwargs.get("env")
            assert isinstance(env, dict)
            _PopenSpy.envs.append(env)
            return types.SimpleNamespace(pid=0)
        return real_popen(cmd, *args, **kwargs)  # type: ignore[call-overload]

    _PopenSpy.envs = []
    monkeypatch.setattr(subprocess, "Popen", spy)
    monkeypatch.delenv("TRAMA_AGENT", raising=False)
    return _PopenSpy


def test_rn509_multi_agents_run_with_trama_agent(popen_spy: type[_PopenSpy]) -> None:
    result = CliRunner().invoke(agent_cmd, ["multi", "x", "-n", "2"])
    assert result.exit_code == 0, result.output
    assert len(popen_spy.envs) == 2
    assert all(env["TRAMA_AGENT"] == "1" for env in popen_spy.envs)


def test_rn509_worktree_agent_runs_with_trama_agent(
    popen_spy: type[_PopenSpy], tmp_path: Path
) -> None:
    import subprocess

    repo = tmp_path / "repo"
    repo.mkdir()
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run([*git, "init", "-q", "-b", "main"], cwd=repo, check=True)
    subprocess.run(
        [*git, "commit", "-q", "--allow-empty", "-m", "x"], cwd=repo, check=True
    )
    result = CliRunner().invoke(
        agent_cmd, ["worktree", "x", str(repo), "--branch", "agent-test"]
    )
    assert result.exit_code == 0, result.output
    assert [env["TRAMA_AGENT"] for env in popen_spy.envs] == ["1"]


def test_rn509_agent_skills_list_has_no_approval_skill() -> None:
    result = CliRunner().invoke(agent_cmd, ["skills"])
    assert result.exit_code == 0
    assert "trama-aprovar" not in result.output


@pytest.mark.parametrize("value", ["1", "true", "TRUE", "yes", " 1 "])
def test_rn509_approve_refuses_agent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    doc = tmp_path / "plan.md"
    doc.write_text("# plan\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TRAMA_AGENT", value)
    result = CliRunner().invoke(main, ["approve", "plan", str(doc), "--by", "x"])
    assert result.exit_code == 1
    assert not (tmp_path / ".trama" / "approvals").exists()


@pytest.mark.parametrize("value", ["1", "true"])
def test_rn509_record_approval_refuses_agent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    from trama.approvals import AgentApprovalError, record_approval

    (tmp_path / "spec.md").write_text("# spec\n")
    monkeypatch.setenv("TRAMA_AGENT", value)
    with pytest.raises(AgentApprovalError):
        record_approval(
            root=tmp_path,
            type="spec",
            document="spec.md",
            approved_by="x <x@y>",
            origin="local",
        )
    assert not (tmp_path / ".trama" / "approvals").exists()


@pytest.mark.parametrize("value", ["", "0", "false"])
def test_rn509_record_approval_allows_humans(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    from trama.approvals import record_approval

    (tmp_path / "spec.md").write_text("# spec\n")
    monkeypatch.setenv("TRAMA_AGENT", value)
    path = record_approval(
        root=tmp_path,
        type="spec",
        document="spec.md",
        approved_by="x <x@y>",
        origin="local",
    )
    assert path.exists()


# A grant that would let a skill run `trama approve`: the command itself,
# `trama *`, or a wildcard wide enough to include it.
_APPROVE_GRANT = re.compile(
    r"Bash\(\s*("
    r"\*"
    r"|uv run \*"
    r"|python3? \*"
    r"|uv run (--project \S+ )?trama (approve\b|\*)"
    r"|trama (approve\b|\*)"
    r")"
)


@pytest.mark.parametrize(
    "header",
    [
        "allowed-tools: Bash(uv run trama approve *)",
        "allowed-tools: Bash(uv run trama *)",
        "allowed-tools: Bash(uv run --project tools/trama trama *)",
        "allowed-tools: Bash(uv run *)",
        "allowed-tools: Bash(python *)",
        "allowed-tools: Bash(python3 *)",
        "allowed-tools: Read, Bash(*)",
    ],
)
def test_rn509_approve_grant_pattern_catches_wildcards(header: str) -> None:
    assert _APPROVE_GRANT.search(header)


def test_rn509_approve_grant_pattern_allows_narrow_grants() -> None:
    assert not _APPROVE_GRANT.search(
        "allowed-tools: Bash(uv run --project tools/trama trama board *)"
    )


def test_rn509_no_skill_grants_trama_approve() -> None:
    approve = _APPROVE_GRANT
    skills = sorted(SKILLS_DIR.glob("*/SKILL.md"))
    assert skills, f"no skills found in {SKILLS_DIR}"
    for skill in skills:
        header = next(
            (
                line
                for line in skill.read_text().splitlines()
                if line.startswith("allowed-tools:")
            ),
            "",
        )
        assert not approve.search(header), f"{skill.parent.name}: {header}"


def test_rn503_approve_skill_does_not_run_trama_approve() -> None:
    # The template denies the approve command to the session (RN-509), so no
    # skill may inject it with `!`; the human types it in their own terminal.
    injected = re.compile(r"^\s*!`[^`]*trama approve\b", re.MULTILINE)
    for skill in sorted(SKILLS_DIR.glob("*/SKILL.md")):
        text = skill.read_text(encoding="utf-8")
        assert not injected.search(text), skill.parent.name


def test_rn503_approve_skill_shows_the_terminal_command() -> None:
    text = (SKILLS_DIR / "approve" / "SKILL.md").read_text(encoding="utf-8")
    assert "uv run --project tools/trama trama approve" in text
    assert "terminal" in text


def test_rn503_approve_skill_keeps_disable_model_invocation() -> None:
    text = (SKILLS_DIR / "approve" / "SKILL.md").read_text(encoding="utf-8")
    header = text.split("---")[1]
    assert re.search(r"^disable-model-invocation:\s*true\s*$", header, re.MULTILINE)
