"""RN-509: `trama agent` refuses the approval skill under its plugin names too."""

import pytest
from click.testing import CliRunner
from trama.cli import agent_cmd

APPROVAL_NAMES = [
    "trama-aprovar",
    "approve",
    "trama-agent:approve",
    "/trama-agent:approve",
]


@pytest.mark.parametrize("skill", APPROVAL_NAMES)
@pytest.mark.parametrize(
    "args",
    [["spawn", "do it"], ["multi", "do it"]],
    ids=["spawn", "multi"],
)
def test_rn509_agent_refuses_the_approval_skill(
    monkeypatch: pytest.MonkeyPatch, args: list[str], skill: str
) -> None:
    monkeypatch.setenv("TRAMA_AGENT", "1")
    result = CliRunner().invoke(agent_cmd, [*args, "--skill", skill])
    assert result.exit_code == 1
    assert "approval skill is blocked" in result.output


@pytest.mark.parametrize("skill", APPROVAL_NAMES)
def test_rn509_agent_worktree_refuses_the_approval_skill(
    monkeypatch: pytest.MonkeyPatch, tmp_path, skill: str
) -> None:
    monkeypatch.setenv("TRAMA_AGENT", "1")
    result = CliRunner().invoke(
        agent_cmd, ["worktree", "do it", str(tmp_path), "--skill", skill]
    )
    assert result.exit_code == 1
    assert "approval skill is blocked" in result.output
