"""RN-813 / T-31: `trama doctor` reports what a project needs for Trama to work."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from click.testing import CliRunner
from trama import __version__
from trama.cli import main
from trama.doctor import run_doctor


def _project(tmp_path: Path, config: str, settings: dict | None = None) -> Path:
    (tmp_path / ".trama").mkdir()
    (tmp_path / ".trama" / "config.toml").write_text(config)
    if settings is not None:
        (tmp_path / ".claude").mkdir()
        (tmp_path / ".claude" / "settings.json").write_text(json.dumps(settings))
    return tmp_path


def _declared(ref: str | None = None) -> dict:
    source: dict = {"source": "github", "repo": "Ryan-R-C/trama"}
    if ref:
        source["ref"] = ref
    return {
        "extraKnownMarketplaces": {"trama": {"source": source}},
        "enabledPlugins": {"trama-agent@trama": True},
    }


def _levels(findings, topic: str) -> list[str]:
    return [f.level for f in findings if f.topic == topic]


def test_rn813_healthy_in_place_project_passes(tmp_path: Path) -> None:
    root = _project(
        tmp_path,
        '[app]\npath = "."\ncheck_command = "cd backend && pytest"\ncode_paths = ["backend/**"]\n',
        _declared(f"trama-agent-v{__version__}"),
    )
    result = CliRunner().invoke(main, ["doctor", "--root", str(root)])
    assert result.exit_code == 0, result.output
    assert "❌" not in result.output and "⚠️" not in result.output


def test_rn813_missing_config_fails(tmp_path: Path) -> None:
    result = CliRunner().invoke(main, ["doctor", "--root", str(tmp_path)])
    assert result.exit_code == 1
    assert "config.toml does not exist" in result.output


def test_rn813_both_check_forms_fail(tmp_path: Path) -> None:
    root = _project(
        tmp_path, '[app]\ncheck_command = "x"\n[[app.check]]\nrun = ["x"]\n'
    )
    assert _levels(run_doctor(root), "check") == ["fail"]


def test_rn813_step_not_on_path_warns(tmp_path: Path) -> None:
    root = _project(tmp_path, '[app]\n[[app.check]]\nrun = ["no-such-tool-xyz"]\n')
    assert _levels(run_doctor(root), "check") == ["warn"]


def test_rn813_in_place_without_code_paths_warns(tmp_path: Path) -> None:
    root = _project(tmp_path, '[app]\npath = "."\ncheck_command = "x"\n')
    assert _levels(run_doctor(root), "adoption") == ["warn"]


def test_rn813_plugin_pinned_to_another_version_warns(tmp_path: Path) -> None:
    root = _project(
        tmp_path, '[app]\ncheck_command = "x"\n', _declared("trama-agent-v0.1.0")
    )
    findings = run_doctor(root)
    assert _levels(findings, "plugin") == ["warn"]
    assert "trama-agent-v0.1.0" in next(
        f.message for f in findings if f.topic == "plugin"
    )


def test_rn813_project_hook_that_repeats_a_plugin_guard_warns(tmp_path: Path) -> None:
    settings = _declared()
    settings["hooks"] = {"Stop": [{"hooks": [{"type": "command", "command": "x"}]}]}
    root = _project(tmp_path, '[app]\ncheck_command = "x"\n', settings)
    assert _levels(run_doctor(root), "hooks") == ["warn"]


def test_rn813_stale_rules_index_fails(tmp_path: Path) -> None:
    root = _project(tmp_path, '[app]\ncheck_command = "x"\n', _declared())
    (root / "AGENTS.md").write_text("rules\n")
    (root / "docs" / "spec").mkdir(parents=True)
    old = hashlib.sha256(b"old rules\n").hexdigest()
    (root / "docs" / "spec" / "02-rules.md").write_text(
        f"| `AGENTS.md` | rules | `{old}` |\n"
    )
    result = CliRunner().invoke(main, ["doctor", "--root", str(root)])
    assert result.exit_code == 1
    assert "trama spec sync" in result.output
