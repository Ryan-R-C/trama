"""Tests for the 'agent' CLI command group (T-24)."""

from click.testing import CliRunner
from trama.cli import agent_cmd


def test_agent_skills() -> None:
    """List available Trama skills."""
    runner = CliRunner()
    result = runner.invoke(agent_cmd, ["skills"])
    assert result.exit_code == 0
    assert "trama-agent:plan" in result.output
    assert "trama-agent:architecture" in result.output


def test_agent_spawn_help() -> None:
    """Spawn command help shows correct options."""
    runner = CliRunner()
    result = runner.invoke(agent_cmd, ["spawn", "--help"])
    assert result.exit_code == 0
    assert "--skill" in result.output
    assert "--profile" in result.output
    assert "--background" in result.output
    assert "--timeout" in result.output


def test_agent_multi_help() -> None:
    """Multi command help shows correct options."""
    runner = CliRunner()
    result = runner.invoke(agent_cmd, ["multi", "--help"])
    assert result.exit_code == 0
    assert "--agents" in result.output or "-n" in result.output
    assert "--coordinate" in result.output


def test_agent_worktree_help() -> None:
    """Worktree command help shows correct options."""
    runner = CliRunner()
    result = runner.invoke(agent_cmd, ["worktree", "--help"])
    assert result.exit_code == 0
    assert "--branch" in result.output
