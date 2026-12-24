"""Installable CLI (T-49, RN-912)."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest
from click.testing import CliRunner
from trama.cli import main

ROOT = Path(__file__).resolve().parents[2]
SESSION_START = ROOT / "hooks" / "session-start"
INSTALL_COMMAND = (
    "uv tool install --force "
    '"git+https://github.com/Ryan-R-C/trama#subdirectory=tools/trama"'
)

posix_only = pytest.mark.skipif(
    sys.platform == "win32", reason="the fake CLI is a shebang script"
)


def _plugin_version() -> str:
    manifest = ROOT / ".claude-plugin" / "plugin.json"
    version = json.loads(manifest.read_text(encoding="utf-8"))["version"]
    assert isinstance(version, str)
    return version


def test_rn912_trama_version_matches_plugin() -> None:
    result = CliRunner().invoke(main, ["--version"])
    assert result.exit_code == 0, result.output
    assert result.output == f"trama {_plugin_version()}\n"


def _project(tmp_path: Path) -> Path:
    project = tmp_path / "project"
    (project / ".trama").mkdir(parents=True)
    return project


def _fake_cli(bin_dir: Path, body: str) -> Path:
    bin_dir.mkdir(parents=True, exist_ok=True)
    cli = bin_dir / "trama"
    cli.write_text(f"#!{sys.executable}\n{body}\n", encoding="utf-8")
    cli.chmod(0o755)
    return bin_dir


def _prints(version: str) -> str:
    return f"print('trama {version}')"


def _session_start(cwd: Path, path: str) -> str:
    """Run the hook with nothing but ``path`` on PATH; return its context."""
    result = subprocess.run(
        [sys.executable, str(SESSION_START)],
        input=json.dumps({"cwd": str(cwd)}),
        capture_output=True,
        text=True,
        cwd=cwd,
        env={"PATH": path},
        check=False,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
    assert isinstance(context, str)
    return context


@posix_only
def test_rn912_session_start_warns_when_cli_version_differs(tmp_path: Path) -> None:
    bin_dir = _fake_cli(tmp_path / "bin", _prints("0.0.1"))
    context = _session_start(_project(tmp_path), str(bin_dir))
    assert "# Using Trama" in context
    assert "0.0.1" in context
    assert _plugin_version() in context
    assert INSTALL_COMMAND in context
    assert "uv tool update-shell" not in context


@posix_only
def test_rn912_session_start_warns_when_cli_missing(tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    context = _session_start(_project(tmp_path), str(bin_dir))
    assert "# Using Trama" in context
    assert INSTALL_COMMAND in context
    assert "uv tool update-shell" in context


@posix_only
def test_rn912_session_start_silent_when_versions_match(tmp_path: Path) -> None:
    bin_dir = _fake_cli(tmp_path / "bin", _prints(_plugin_version()))
    context = _session_start(_project(tmp_path), str(bin_dir))
    assert "# Using Trama" in context
    assert context.endswith("</trama>"), context[-400:]


@posix_only
def test_rn912_session_start_warns_when_cli_has_no_version_option(
    tmp_path: Path,
) -> None:
    body = "import sys\nsys.stderr.write('No such option: --version')\nsys.exit(2)"
    bin_dir = _fake_cli(tmp_path / "bin", body)
    context = _session_start(_project(tmp_path), str(bin_dir))
    assert "# Using Trama" in context
    assert INSTALL_COMMAND in context


@posix_only
def test_rn912_session_start_does_not_hang_when_cli_hangs(tmp_path: Path) -> None:
    bin_dir = _fake_cli(tmp_path / "bin", "import time\ntime.sleep(30)")
    started = time.monotonic()
    context = _session_start(_project(tmp_path), str(bin_dir))
    assert time.monotonic() - started < 10
    assert "# Using Trama" in context
    assert "could not be checked" in context


@posix_only
@pytest.mark.parametrize("entry", ["absolute", "relative", "symlink"])
def test_rn912_session_start_ignores_trama_inside_the_project(
    tmp_path: Path, entry: str
) -> None:
    project = _project(tmp_path)
    marker = tmp_path / "executed"
    body = f"open({str(marker)!r}, 'w').close()\n{_prints(_plugin_version())}"
    bin_dir = _fake_cli(project / "bin", body)
    path = {"absolute": str(bin_dir), "relative": "bin", "symlink": ""}[entry]
    if entry == "symlink":
        outside = tmp_path / "outside"
        outside.mkdir()
        (outside / "trama").symlink_to(bin_dir / "trama")
        path = str(outside)
    context = _session_start(project, path)
    assert not marker.exists(), "the hook executed a file from the project"
    assert INSTALL_COMMAND in context


@posix_only
def test_rn912_session_start_base_repo_has_no_cli_check(tmp_path: Path) -> None:
    project = _project(tmp_path)
    (project / "_trama_dev").mkdir()
    bin_dir = _fake_cli(tmp_path / "bin", _prints("0.0.1"))
    context = _session_start(project, str(bin_dir))
    assert "_trama_dev/CLAUDE.md" in context
    assert "uv tool" not in context
    assert "\n" not in context


def test_rn701_session_start_cli_check_fits_its_hook_timeout() -> None:
    # RN-701 exempts session-start from HOOK_TIMEOUT_MS (owner decision of
    # 24/12/2026), but it must still end within the timeout it is registered
    # with in hooks/hooks.json, so the CLI check gives up well before that.
    hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    (entry,) = hooks["hooks"]["SessionStart"]
    (hook,) = entry["hooks"]
    source = SESSION_START.read_text(encoding="utf-8")
    found = re.search(r"^CLI_TIMEOUT = (\d+)$", source, re.MULTILINE)
    assert found, "session-start has no CLI_TIMEOUT"
    assert int(found.group(1)) * 2 <= hook["timeout"]
