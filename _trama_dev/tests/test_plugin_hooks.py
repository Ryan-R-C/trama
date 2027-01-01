"""T-48: the guards and the subagents come from the plugin (RN-909, RN-911).

The plugin registers the guards in ``hooks/hooks.json`` and the scaffold's
``.claude/settings.json`` registers no hooks (only permissions, the sandbox and
the plugin declaration), so no guard runs twice. Each guard finds the project folder like the session-start hook
(the session folder or its nearest ancestor with ``.trama/``) and does nothing
outside a Trama project. Subagents live in ``agents/`` with the final English
names, so Claude Code loads them as ``trama-agent:<name>``.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
HOOKS = ROOT / "hooks"
HOOKS_JSON = HOOKS / "hooks.json"
RUN_HOOK = HOOKS / "run-hook"
AGENTS = ROOT / "agents"
SETTINGS = ROOT / ".claude" / "settings.json"

GUARDS = {
    "scope_guard.py": ("PreToolUse", {"Edit", "Write"}),
    "secrets_guard.py": ("PreToolUse", {"Read", "Edit", "Write", "Bash"}),
    "formatter.py": ("PostToolUse", {"Edit", "Write"}),
    "final_check.py": ("Stop", set()),
}
AGENT_NAMES = {
    "explorer",
    "planner",
    "implementer",
    "architecture-reviewer",
    "security-reviewer",
}
# Plugin subagents cannot set these (Claude Code ignores them for security).
PLUGIN_AGENT_FORBIDDEN = {"hooks", "mcpServers", "permissionMode", "permission_mode"}


def _plugin_hooks() -> dict:
    data = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))
    hooks = data["hooks"]
    assert isinstance(hooks, dict)
    return hooks


def _entries_for(script: str) -> list[tuple[str, dict, dict]]:
    found = []
    for event, groups in _plugin_hooks().items():
        for group in groups:
            for hook in group["hooks"]:
                if script in hook["command"]:
                    found.append((event, group, hook))
    return found


def _env_without_session() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}


def _run(script: str, payload: dict, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(HOOKS / script)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=str(cwd),
        env={**_env_without_session(), "TRAMA_TEST_BRANCH": "t-003-1-feature"},
        timeout=60,
        check=False,
    )


def _frontmatter(path: Path) -> dict:
    match = re.match(r"^---\n(.*?)\n---\n", path.read_text(encoding="utf-8"), re.DOTALL)
    assert match, f"{path.name} has no YAML frontmatter"
    data = yaml.safe_load(match.group(1))
    assert isinstance(data, dict)
    return data


# --- Registration: one place only -------------------------------------------


@pytest.mark.parametrize("script", sorted(GUARDS))
def test_t48_plugin_registers_each_guard_once(script: str) -> None:
    event, tools = GUARDS[script]
    entries = _entries_for(script)
    assert len(entries) == 1, f"{script} registered {len(entries)} times"
    found_event, group, hook = entries[0]
    assert found_event == event
    assert set(filter(None, group.get("matcher", "").split("|"))) == tools
    assert hook["command"].startswith('sh "${CLAUDE_PLUGIN_ROOT}/hooks/run-hook" ')
    assert hook.get("timeout"), f"{script} has no timeout"


@pytest.mark.parametrize("script", sorted(GUARDS))
def test_t48_registered_guard_files_exist(script: str) -> None:
    assert (HOOKS / script).is_file()


def test_t48_scaffold_settings_register_no_hooks() -> None:
    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    assert "hooks" not in settings, "a guard in settings.json would run twice"
    # Beyond permissions and the sandbox, only the plugin declaration (RN-909).
    assert set(settings) <= {
        "$schema",
        "permissions",
        "sandbox",
        "extraKnownMarketplaces",
        "enabledPlugins",
    }
    assert "Bash(*trama approve*)" in settings["permissions"]["deny"]


def test_t48_hooks_left_the_scaffold_folder() -> None:
    assert not list((ROOT / ".trama" / "hooks").glob("*.py"))


# --- run-hook: first working Python, exit code kept --------------------------


def test_rn911_run_hook_is_posix_shell() -> None:
    text = RUN_HOOK.read_text(encoding="utf-8")
    assert text.startswith("#!/bin/sh\n")
    assert RUN_HOOK.stat().st_mode & stat.S_IXUSR


def _fake_bin(tmp_path: Path, names: list[str], broken: tuple[str, ...] = ()) -> Path:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name in names:
        (bin_dir / name).symlink_to(sys.executable)
    for name in broken:
        # Like the Microsoft Store alias: the command exists but fails.
        fake = bin_dir / name
        fake.write_text("#!/bin/sh\nexit 9009\n")
        fake.chmod(0o755)
    for tool in ("dirname",):
        found = shutil.which(tool)
        assert found, f"{tool} not on PATH"
        (bin_dir / tool).symlink_to(found)
    return bin_dir


def _run_hook_script(
    tmp_path: Path,
    script: str,
    path_names: list[str],
    *extra: str,
    broken: tuple[str, ...] = (),
    cwd: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    hooks = tmp_path / "plugin" / "hooks"
    hooks.mkdir(parents=True)
    shutil.copy(RUN_HOOK, hooks / "run-hook")
    (hooks / script).write_text(
        "import sys\nsys.stdin.read()\nprint('blocked', file=sys.stderr)\nsys.exit(2)\n"
    )
    bin_dir = _fake_bin(tmp_path, path_names, broken)
    if cwd is None:
        cwd = tmp_path / "project"
        (cwd / ".trama").mkdir(parents=True)
    sh = shutil.which("sh")
    assert sh
    return subprocess.run(
        [sh, str(hooks / "run-hook"), script, *extra],
        input="{}",
        capture_output=True,
        text=True,
        cwd=str(cwd),
        env={"PATH": str(bin_dir)},
        timeout=60,
        check=False,
    )


def test_rn911_run_hook_keeps_the_block_and_does_not_fall_through(
    tmp_path: Path,
) -> None:
    result = _run_hook_script(tmp_path, "guard.py", ["python3", "python"])
    assert result.returncode == 2
    assert result.stderr.count("blocked") == 1


def test_rn911_run_hook_falls_back_to_python(tmp_path: Path) -> None:
    result = _run_hook_script(tmp_path, "guard.py", ["python"])
    assert result.returncode == 2
    assert "blocked" in result.stderr


def test_rn911_run_hook_skips_a_python3_that_fails(tmp_path: Path) -> None:
    result = _run_hook_script(tmp_path, "guard.py", ["python"], broken=("python3",))
    assert result.returncode == 2
    assert "blocked" in result.stderr


def test_rn706_run_hook_without_python_blocks_inside_a_project(tmp_path: Path) -> None:
    blocked = _run_hook_script(tmp_path / "a", "guard.py", [])
    assert blocked.returncode == 2
    assert "no working Python" in blocked.stderr
    formatter = _run_hook_script(tmp_path / "b", "fmt.py", [], "0")
    assert formatter.returncode == 0


def test_rn911_run_hook_without_python_lets_other_repos_through(
    tmp_path: Path,
) -> None:
    other = tmp_path / "other-repo"
    other.mkdir()
    result = _run_hook_script(tmp_path, "guard.py", [], cwd=other)
    assert result.returncode == 0
    assert result.stderr == ""


# --- Project folder: nothing outside, fail closed inside --------------------


def _edit(path: Path, cwd: Path) -> dict:
    return {
        "tool_name": "Edit",
        "tool_input": {"file_path": str(path)},
        "cwd": str(cwd),
        "session_id": "t48",
    }


def test_rn911_guards_do_nothing_outside_a_trama_project(tmp_path: Path) -> None:
    other = tmp_path / "other-repo"
    (other / "app").mkdir(parents=True)
    read_env = {
        "tool_name": "Read",
        "tool_input": {"file_path": str(other / ".env")},
        "cwd": str(other),
        "session_id": "t48",
    }
    assert _run("secrets_guard.py", read_env, other).returncode == 0
    edit = _edit(other / "app" / "main.py", other)
    assert _run("scope_guard.py", edit, other).returncode == 0
    assert _run("formatter.py", edit, other).returncode == 0
    stop = {"session_id": "t48", "cwd": str(other)}
    assert _run("final_check.py", stop, other).returncode == 0
    assert not (other / ".trama").exists()


def test_rn911_secrets_guard_blocks_inside_a_subfolder(tmp_path: Path) -> None:
    project = tmp_path / "project"
    (project / ".trama").mkdir(parents=True)
    (project / "app").mkdir()
    payload = {
        "tool_name": "Read",
        "tool_input": {"file_path": str(project / ".env")},
        "cwd": str(project / "app"),
        "session_id": "t48",
    }
    result = _run("secrets_guard.py", payload, project / "app")
    assert result.returncode == 2


def test_rn911_scope_guard_uses_the_project_root_from_a_subfolder(
    tmp_path: Path,
) -> None:
    project = tmp_path / "project"
    (project / ".trama" / "approvals").mkdir(parents=True)
    (project / "app" / "services").mkdir(parents=True)
    payload = _edit(project / "app" / "services" / "x.py", project / "app")
    result = _run("scope_guard.py", payload, project / "app")
    assert result.returncode == 2
    assert "No valid plan approval" in result.stderr


def test_rn911_project_dir_from_environment_wins(tmp_path: Path) -> None:
    project = tmp_path / "project"
    (project / ".trama").mkdir(parents=True)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    payload = {
        "tool_name": "Read",
        "tool_input": {"file_path": str(project / ".env")},
        "cwd": str(elsewhere),
        "session_id": "t48",
    }
    result = subprocess.run(
        [sys.executable, str(HOOKS / "secrets_guard.py")],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=str(elsewhere),
        env={**_env_without_session(), "CLAUDE_PROJECT_DIR": str(project)},
        timeout=60,
        check=False,
    )
    assert result.returncode == 2


def _scope_project(tmp_path: Path) -> Path:
    project = tmp_path / "real-project"
    (project / ".trama" / "approvals").mkdir(parents=True)
    (project / "app").mkdir()
    (project / "docs" / "spec").mkdir(parents=True)
    return project


def test_rn706_scope_guard_follows_a_symlinked_project(tmp_path: Path) -> None:
    project = _scope_project(tmp_path)
    link = tmp_path / "linked-project"
    link.symlink_to(project, target_is_directory=True)
    payload = _edit(link / "app" / "x.py", link)
    result = _run("scope_guard.py", payload, link)
    assert result.returncode == 2
    assert "No valid plan approval" in result.stderr


def test_rn706_scope_guard_resolves_dot_dot(tmp_path: Path) -> None:
    project = _scope_project(tmp_path)
    sneaky = f"{project}/docs/spec/../../app/x.py"
    payload = {
        "tool_name": "Edit",
        "tool_input": {"file_path": sneaky},
        "cwd": str(project),
        "session_id": "t48",
    }
    result = _run("scope_guard.py", payload, project)
    assert result.returncode == 2


def test_rn911_file_inside_a_project_wins_over_a_parent_session(
    tmp_path: Path,
) -> None:
    project = _scope_project(tmp_path)
    payload = {
        "tool_name": "Read",
        "tool_input": {"file_path": str(project / ".env")},
        "cwd": str(tmp_path),
        "session_id": "t48",
    }
    assert _run("secrets_guard.py", payload, tmp_path).returncode == 2
    edit = _edit(project / "app" / "x.py", tmp_path)
    assert _run("scope_guard.py", edit, tmp_path).returncode == 2


def test_rn701_guards_use_only_the_standard_library() -> None:
    allowed = set(sys.stdlib_module_names) | {"_project", "__future__"}
    for script in [*GUARDS, "_project.py"]:
        tree = (HOOKS / script).read_text(encoding="utf-8")
        for match in re.finditer(r"^(?:from|import)\s+([\w.]+)", tree, re.MULTILINE):
            top = match.group(1).split(".")[0]
            assert top in allowed, f"{script} imports {top}"


# --- Subagents: plugin folder and names -------------------------------------


def test_t48_agents_are_in_the_plugin_with_final_names() -> None:
    files = {p.stem: p for p in AGENTS.glob("*.md")}
    assert set(files) == AGENT_NAMES
    for stem, path in files.items():
        meta = _frontmatter(path)
        assert meta["name"] == stem
        assert meta.get("description")
        assert not PLUGIN_AGENT_FORBIDDEN & set(meta), f"{stem}: {set(meta)}"


@pytest.mark.parametrize("name", ["architecture-reviewer", "security-reviewer"])
def test_t48_reviewers_never_edit(name: str) -> None:
    meta = _frontmatter(AGENTS / f"{name}.md")
    denied = {t.strip() for t in str(meta.get("disallowedTools", "")).split(",")}
    assert {"Edit", "Write"} <= denied
    tools = {t.strip() for t in str(meta.get("tools", "")).split(",")}
    assert not {"Edit", "Write"} & tools


def test_t48_review_skill_names_agents_that_exist() -> None:
    text = (ROOT / "skills" / "review" / "SKILL.md").read_text(encoding="utf-8")
    named = set(re.findall(r"trama-agent:([a-z-]+-reviewer)", text))
    assert named == {"architecture-reviewer", "security-reviewer"}
    for name in named:
        assert (AGENTS / f"{name}.md").is_file()


def test_t48_no_old_agent_names_left() -> None:
    old = re.compile(r"trama-(revisor|explorador|planejador|implementador)")
    for folder in ("skills", "agents"):
        for path in (ROOT / folder).rglob("*.md"):
            assert not old.search(path.read_text(encoding="utf-8")), path


def test_rn704_formatter_never_blocks_inside_a_project(tmp_path: Path) -> None:
    # Inside a Trama project the formatter reaches its formatting path; it
    # must still let the edit through (exit 0), whatever the file is.
    project = tmp_path / "project"
    (project / ".trama").mkdir(parents=True)
    (project / "notes.txt").write_text("plain text\n", encoding="utf-8")
    for path in (project / "notes.txt", project / "app" / "missing.py"):
        result = _run("formatter.py", _edit(path, project), project)
        assert result.returncode == 0, result.stderr
        assert "Traceback" not in result.stderr
