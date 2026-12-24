"""Entry skill and session start of the plugin (T-47, RN-910, RN-911)."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SKILLS_DIR = ROOT / "skills"
ENTRY_SKILL = SKILLS_DIR / "using-trama" / "SKILL.md"
HOOKS_JSON = ROOT / "hooks" / "hooks.json"
SESSION_START = ROOT / "hooks" / "session-start"
WORD_LIMIT = 650
CONTEXT_LIMIT = 10_000
# Skills the agent must never invoke: the human types them (RN-509, RN-609).
GATE_SKILLS = {"approve", "publish", "guided-test"}


def _frontmatter(skill_md: Path) -> dict:
    match = re.match(
        r"^---\n(.*?)\n---\n", skill_md.read_text(encoding="utf-8"), re.DOTALL
    )
    assert match
    data = yaml.safe_load(match.group(1))
    assert isinstance(data, dict)
    return data


def _run_session_start(
    cwd: Path, payload: dict | None = None, script: Path = SESSION_START
) -> dict:
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
    result = subprocess.run(
        [sys.executable, str(script)],
        input=json.dumps(payload if payload is not None else {"cwd": str(cwd)}),
        capture_output=True,
        text=True,
        cwd=cwd,
        env=env,
        check=False,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    out = json.loads(result.stdout)
    assert out["hookSpecificOutput"]["hookEventName"] == "SessionStart"
    return out


def _context(out: dict) -> str:
    context = out["hookSpecificOutput"]["additionalContext"]
    assert isinstance(context, str)
    return context


def _referenced_skills(text: str) -> list[tuple[str, bool]]:
    """(skill, typed_by_human) for every trama-agent:<name> in the text."""
    return [
        (m.group(2), m.group(1) == "/")
        for m in re.finditer(r"(/?)trama-agent:([a-z][a-z-]*)", text)
    ]


def test_rn910_entry_skill_is_short() -> None:
    assert len(ENTRY_SKILL.read_text(encoding="utf-8").split()) <= WORD_LIMIT


def test_rn910_routing_cites_only_skills_that_exist() -> None:
    text = ENTRY_SKILL.read_text(encoding="utf-8")
    missing = {
        name for name, _ in _referenced_skills(text) if not (SKILLS_DIR / name).is_dir()
    }
    assert not missing, f"using-trama routes to skills that don't exist: {missing}"


def test_rn910_entry_skill_never_invokes_a_gate() -> None:
    text = ENTRY_SKILL.read_text(encoding="utf-8")
    invoked = {
        name for name, typed_by_human in _referenced_skills(text) if not typed_by_human
    }
    assert not invoked & GATE_SKILLS
    # A gate shows up only as the command the human types.
    assert "trama approve spec" in text
    assert "trama approve plan" in text
    assert "own terminal" in text


def test_rn503_gate_rows_give_the_terminal_command() -> None:
    rows = [
        line
        for line in ENTRY_SKILL.read_text(encoding="utf-8").splitlines()
        if line.startswith("|") and "valid approval" in line
    ]
    assert len(rows) == 2
    for row, gate in zip(rows, ("spec", "plan"), strict=True):
        assert f"uv run --project tools/trama trama approve {gate}" in row


def test_rn910_skills_the_entry_skill_invokes_are_model_invocable() -> None:
    text = ENTRY_SKILL.read_text(encoding="utf-8")
    for name in {
        name for name, typed_by_human in _referenced_skills(text) if not typed_by_human
    }:
        fm = _frontmatter(SKILLS_DIR / name / "SKILL.md")
        assert fm.get("disable-model-invocation") is not True, name


def test_rn509_gate_skills_stay_human_only() -> None:
    for name in GATE_SKILLS:
        skill_md = SKILLS_DIR / name / "SKILL.md"
        if skill_md.is_file():
            assert _frontmatter(skill_md).get("disable-model-invocation") is True, name


def test_rn911_hooks_json_starts_the_session_hook() -> None:
    hooks = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))["hooks"]
    [entry] = hooks["SessionStart"]
    assert entry["matcher"] == "startup|clear|compact"
    [hook] = entry["hooks"]
    assert hook["type"] == "command"
    assert "${CLAUDE_PLUGIN_ROOT}/hooks/session-start" in hook["command"]
    assert hook["timeout"] <= 10


def test_rn911_hook_falls_back_when_python3_is_missing(tmp_path: Path) -> None:
    """Git Bash on Windows often has `python` or `py` but no `python3`."""
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("bash not available")
    [entry] = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))["hooks"][
        "SessionStart"
    ]
    command = entry["hooks"][0]["command"]
    assert "python3 " in command and "python " in command and "py -3 " in command
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "python").symlink_to(sys.executable)
    env = {"PATH": str(bin_dir), "CLAUDE_PLUGIN_ROOT": str(ROOT), "HOME": str(tmp_path)}
    result = subprocess.run(
        [bash, "-c", command],
        input=json.dumps({"cwd": str(tmp_path)}),
        capture_output=True,
        text=True,
        env=env,
        check=False,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert "no .trama/" in _context(json.loads(result.stdout))


def test_rn911_hooks_json_points_only_to_files_that_exist() -> None:
    text = HOOKS_JSON.read_text(encoding="utf-8")
    for rel in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^\"\s\\]+)", text):
        assert (ROOT / rel).is_file(), rel


def test_rn701_session_start_uses_only_the_standard_library() -> None:
    source = SESSION_START.read_text(encoding="utf-8")
    imported = set(re.findall(r"^(?:import|from) (\w+)", source, re.MULTILINE))
    assert imported <= {
        "__future__",
        "json",
        "os",
        "pathlib",
        "re",
        "shutil",
        "subprocess",
        "sys",
    }
    assert "trama" not in imported


def test_rn911_trama_project_gets_the_entry_skill(tmp_path: Path) -> None:
    (tmp_path / ".trama").mkdir()
    context = _context(_run_session_start(tmp_path))
    assert len(context) < CONTEXT_LIMIT
    assert "# Using Trama" in context
    assert "| invoke `trama-agent:interview` |" in context
    assert not context.lstrip().startswith("---"), "frontmatter leaked into the context"


def test_rn911_other_folder_gets_one_short_line(tmp_path: Path) -> None:
    context = _context(_run_session_start(tmp_path))
    assert "\n" not in context
    assert len(context) < 400
    assert "no .trama/" in context
    # Starting a project is named only through skills that exist.
    for name, _ in _referenced_skills(context):
        assert (SKILLS_DIR / name).is_dir(), name


def test_rn911_project_dir_comes_from_the_hook_input(tmp_path: Path) -> None:
    project = tmp_path / "project"
    (project / ".trama").mkdir(parents=True)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    context = _context(_run_session_start(elsewhere, {"cwd": str(project)}))
    assert "# Using Trama" in context


@pytest.mark.parametrize("stdin", ["", "not json", "[1, 2]"])
def test_rn911_bad_input_never_breaks_the_session(tmp_path: Path, stdin: str) -> None:
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
    result = subprocess.run(
        [sys.executable, str(SESSION_START)],
        input=stdin,
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env=env,
        check=False,
        timeout=30,
    )
    assert result.returncode == 0
    json.loads(result.stdout)


def test_rn911_subfolder_of_a_project_asks_to_open_the_root(tmp_path: Path) -> None:
    (tmp_path / ".trama").mkdir()
    app = tmp_path / "app" / "src"
    app.mkdir(parents=True)
    context = _context(_run_session_start(app))
    assert "no .trama/" not in context
    assert str(tmp_path.resolve()) in context
    assert "Open the session at that root" in context


@pytest.mark.parametrize("subfolder", ["", "tools"])
def test_rn911_base_repo_is_not_routed(tmp_path: Path, subfolder: str) -> None:
    (tmp_path / ".trama").mkdir()
    (tmp_path / "_trama_dev").mkdir()
    session = tmp_path / subfolder
    session.mkdir(exist_ok=True)
    context = _context(_run_session_start(session))
    assert "_trama_dev/CLAUDE.md" in context
    assert "# Using Trama" not in context


def test_rn911_this_repository_is_the_base_repo() -> None:
    context = _context(_run_session_start(ROOT))
    assert "Trama base repository" in context


def test_rn911_failed_skill_read_does_not_deny_the_project(tmp_path: Path) -> None:
    plugin = tmp_path / "plugin"
    (plugin / "hooks").mkdir(parents=True)
    script = plugin / "hooks" / "session-start"
    shutil.copy(SESSION_START, script)
    project = tmp_path / "project"
    (project / ".trama").mkdir(parents=True)
    context = _context(_run_session_start(project, script=script))
    assert "no .trama/" not in context
    assert "trama-agent:using-trama" in context


def test_rn911_unexpected_hook_error_does_not_claim_a_project(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import importlib.machinery
    import importlib.util
    import io

    loader = importlib.machinery.SourceFileLoader(
        "trama_session_start", str(SESSION_START)
    )
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec
    hook = importlib.util.module_from_spec(spec)
    loader.exec_module(hook)

    def broken(start: Path) -> str:
        raise PermissionError("cannot read the folder")

    monkeypatch.setattr(hook, "context_for", broken)
    monkeypatch.setattr("sys.stdin", io.StringIO("{}"))
    assert hook.main() == 0
    context = json.loads(capsys.readouterr().out)["hookSpecificOutput"][
        "additionalContext"
    ]
    assert "This is a Trama project" not in context
    assert "If this is a Trama project" in context
