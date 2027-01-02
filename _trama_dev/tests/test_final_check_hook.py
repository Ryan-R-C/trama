"""RN-705: the Stop hook runs the app's check and limits how often it blocks.

In a scaffold (the app has its own git repository) the hook looks for changes
in the app and runs ``[app] check_command`` there. In the base repository, with
no app, it keeps running ``make check`` at the root (owner decision, 31/12).
"""

from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HOOK = ROOT / "hooks" / "final_check.py"
GIT_VARS = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR")

CHECK_SCRIPT = """\
import pathlib
import sys

control = pathlib.Path(sys.argv[1])
(control / "ran").write_text("yes")
count = int((control / "lines").read_text())
for number in range(1, count + 1):
    print(f"output line {number:02d}")
sys.exit(int((control / "code").read_text()))
"""


def _env(**extra: str) -> dict[str, str]:
    drop = (*GIT_VARS, "CLAUDE_PROJECT_DIR")
    env = {k: v for k, v in os.environ.items() if k not in drop}
    # The user's git config (gpgsign, hooksPath, excludes) must not reach git.
    isolated = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    return {**env, **isolated, **extra}


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        cwd=repo,
        env=_env(),
        check=True,
        capture_output=True,
        timeout=30,
    )


def _commit_all(repo: Path) -> None:
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "init", "--allow-empty")


class Scaffold:
    def __init__(self, tmp_path: Path, app_path: str = "app") -> None:
        self.root = tmp_path / "scaffold"
        self.app = self.root / app_path
        self.control = tmp_path / "control"
        for folder in (self.root / ".trama", self.app, self.control):
            folder.mkdir(parents=True)
        (self.root / ".gitignore").write_text(f"{app_path}/\n.trama/tmp/\n")
        self.make_marker = self.control / "make-ran"
        (self.root / "Makefile").write_text(f"check:\n\ttouch {self.make_marker}\n")
        (self.app / "check.py").write_text(CHECK_SCRIPT)
        self.command = shlex.join([sys.executable, "check.py", str(self.control)])
        self.set_check(code=1, lines=1)
        self.configure()
        _commit_all(self.app)
        _commit_all(self.root)

    def set_check(self, code: int, lines: int = 1) -> None:
        (self.control / "code").write_text(str(code))
        (self.control / "lines").write_text(str(lines))

    def configure(
        self, params: str = "", command: str | None = None, app: str = ""
    ) -> None:
        command = self.command if command is None else command
        text = "[app]\n" + app
        if command:
            text += f"check_command = {json.dumps(command)}\n"
        if params:
            text += "[params]\n" + params + "\n"
        (self.root / ".trama" / "config.toml").write_text(text)

    def change_app(self) -> None:
        (self.app / "new_file.py").write_text("x = 1\n")

    @property
    def check_ran(self) -> bool:
        return (self.control / "ran").exists()


def _stop(
    root: Path, session: str = "s1", **env: str
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps({"session_id": session, "cwd": str(root)}),
        capture_output=True,
        text=True,
        cwd=str(root),
        env=_env(CLAUDE_PROJECT_DIR=str(root), **env),
        timeout=60,
        check=False,
    )


def test_rn705_stop_runs_check_command_in_the_app_when_the_app_changed(
    tmp_path: Path,
) -> None:
    scaffold = Scaffold(tmp_path)
    scaffold.change_app()
    result = _stop(scaffold.root)
    assert result.returncode == 2, result.stderr
    assert "output line 01" in result.stderr
    assert "attempt 1/3" in result.stderr
    assert "check.py" in result.stderr
    assert scaffold.check_ran
    assert not scaffold.make_marker.exists()


def test_rn705_stop_ignores_changes_outside_the_app(tmp_path: Path) -> None:
    scaffold = Scaffold(tmp_path)
    (scaffold.root / "notes.md").write_text("scaffold change\n")
    result = _stop(scaffold.root)
    assert result.returncode == 0, result.stderr
    assert not scaffold.check_ran
    assert not scaffold.make_marker.exists()


def test_rn705_stop_ignores_git_variables_from_the_environment(
    tmp_path: Path,
) -> None:
    scaffold = Scaffold(tmp_path)
    scaffold.change_app()
    result = _stop(
        scaffold.root,
        GIT_DIR=str(scaffold.root / ".git"),
        GIT_WORK_TREE=str(scaffold.root),
    )
    assert result.returncode == 2, result.stderr
    assert scaffold.check_ran


def test_rn705_stop_follows_app_path(tmp_path: Path) -> None:
    scaffold = Scaffold(tmp_path, app_path="product")
    scaffold.configure(app='path = "product"\n')
    scaffold.change_app()
    result = _stop(scaffold.root)
    assert result.returncode == 2, result.stderr
    assert scaffold.check_ran


def test_rn705_stop_passes_when_the_check_passes(tmp_path: Path) -> None:
    scaffold = Scaffold(tmp_path)
    scaffold.configure(params="MAX_STOP_RETRIES = 1")
    scaffold.change_app()
    assert _stop(scaffold.root).returncode == 2
    scaffold.set_check(code=0)
    assert _stop(scaffold.root).returncode == 0
    scaffold.set_check(code=1)
    result = _stop(scaffold.root)
    assert result.returncode == 2, result.stderr
    assert "attempt 1/1" in result.stderr


def test_rn705_stop_shows_the_last_stop_output_lines(tmp_path: Path) -> None:
    scaffold = Scaffold(tmp_path)
    scaffold.configure(params="STOP_OUTPUT_LINES = 3")
    scaffold.set_check(code=1, lines=10)
    scaffold.change_app()
    result = _stop(scaffold.root)
    assert result.returncode == 2, result.stderr
    shown = [n for n in range(1, 11) if f"output line {n:02d}" in result.stderr]
    assert shown == [8, 9, 10]


def test_rn705_stop_lets_the_turn_end_after_max_stop_retries(tmp_path: Path) -> None:
    scaffold = Scaffold(tmp_path)
    scaffold.change_app()
    for attempt in (1, 2, 3):
        result = _stop(scaffold.root)
        assert result.returncode == 2, result.stderr
        assert f"attempt {attempt}/3" in result.stderr
    fourth = _stop(scaffold.root)
    assert fourth.returncode == 0, fourth.stderr
    assert "need you" in fourth.stderr
    # Stderr of a hook that exits 0 is not shown to the human; this is.
    assert "need you" in json.loads(fourth.stdout)["systemMessage"]
    assert _stop(scaffold.root).returncode == 2


def test_rn705_stop_reads_max_stop_retries_from_config(tmp_path: Path) -> None:
    scaffold = Scaffold(tmp_path)
    scaffold.configure(params="MAX_STOP_RETRIES = 1")
    scaffold.change_app()
    assert _stop(scaffold.root).returncode == 2
    assert _stop(scaffold.root).returncode == 0


def test_rn705_stop_counts_per_session(tmp_path: Path) -> None:
    scaffold = Scaffold(tmp_path)
    scaffold.configure(params="MAX_STOP_RETRIES = 1")
    scaffold.change_app()
    assert _stop(scaffold.root, "a").returncode == 2
    assert _stop(scaffold.root, "b").returncode == 2
    assert _stop(scaffold.root, "a").returncode == 0
    assert _stop(scaffold.root, "b").returncode == 0


def test_rn705_stop_without_check_command_warns_and_does_not_block(
    tmp_path: Path,
) -> None:
    scaffold = Scaffold(tmp_path)
    scaffold.configure(command="")
    scaffold.change_app()
    result = _stop(scaffold.root)
    assert result.returncode == 0, result.stderr
    assert "check_command" in result.stderr
    assert "config.toml" in result.stderr
    assert "check_command" in json.loads(result.stdout)["systemMessage"]
    assert not scaffold.make_marker.exists()


@pytest.mark.parametrize(
    "config",
    [
        "[app\n",
        '[params]\nMAX_STOP_RETRIES = "3"\n',
        "[params]\nMAX_STOP_RETRIES = true\n",
        "[params]\nSTOP_OUTPUT_LINES = 1.5\n",
        "[app]\ncheck_command = 3\n",
        "app = 1\n",
    ],
)
def test_rn705_stop_with_an_unreadable_config_blocks_without_traceback(
    tmp_path: Path, config: str
) -> None:
    scaffold = Scaffold(tmp_path)
    (scaffold.root / ".trama" / "config.toml").write_text(config)
    scaffold.change_app()
    for _ in range(3):
        result = _stop(scaffold.root)
        assert result.returncode == 2, result.stderr
        assert "config.toml" in result.stderr
        assert "Traceback" not in result.stderr
    assert _stop(scaffold.root).returncode == 0


@pytest.mark.skipif(shutil.which("make") is None, reason="make not on PATH")
@pytest.mark.parametrize("app_folder", [False, True])
def test_rn705_base_repo_keeps_make_check_at_the_root(
    tmp_path: Path, app_folder: bool
) -> None:
    root = tmp_path / "base"
    (root / ".trama").mkdir(parents=True)
    if app_folder:  # not its own git repository
        (root / "app").mkdir()
        (root / "app" / "x.py").write_text("x = 1\n")
    _commit_all(root)
    makefile = root / "Makefile"
    makefile.write_text("check:\n\t@echo base check failed\n\t@false\n")
    failed = _stop(root)
    assert failed.returncode == 2, failed.stderr
    assert "base check failed" in failed.stderr
    assert "make check" in failed.stderr
    makefile.write_text("check:\n\t@true\n")
    passed = _stop(root)
    assert passed.returncode == 0, passed.stderr


def test_rn705_stop_check_command_not_found_is_a_failure(tmp_path: Path) -> None:
    scaffold = Scaffold(tmp_path)
    scaffold.configure(command="no-such-command-xyz")
    scaffold.change_app()
    result = _stop(scaffold.root)
    assert result.returncode == 2, result.stderr
    assert "no-such-command-xyz" in result.stderr
    assert "Traceback" not in result.stderr


def test_rn705_stop_without_tomllib_warns_and_does_not_block(tmp_path: Path) -> None:
    # Python 3.10, which run-hook accepts, has no tomllib.
    scaffold = Scaffold(tmp_path)
    scaffold.change_app()
    code = (
        "import runpy, sys; sys.modules['tomllib'] = None; "
        f"sys.path.insert(0, {str(HOOK.parent)!r}); sys.argv = [{str(HOOK)!r}]; "
        f"runpy.run_path({str(HOOK)!r}, run_name='__main__')"
    )
    for _ in range(2):
        result = subprocess.run(
            [sys.executable, "-c", code],
            input=json.dumps({"session_id": "s1", "cwd": str(scaffold.root)}),
            capture_output=True,
            text=True,
            cwd=str(scaffold.root),
            env=_env(CLAUDE_PROJECT_DIR=str(scaffold.root)),
            timeout=60,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        assert "Python 3.11" in json.loads(result.stdout)["systemMessage"]
        assert "Traceback" not in result.stderr
    assert not scaffold.check_ran


def test_rn705_stop_no_changes_resets_the_counter(tmp_path: Path) -> None:
    scaffold = Scaffold(tmp_path)
    scaffold.change_app()
    assert "attempt 1/3" in _stop(scaffold.root).stderr
    assert "attempt 2/3" in _stop(scaffold.root).stderr
    _git(scaffold.app, "add", "-A")
    _git(scaffold.app, "commit", "-q", "-m", "change")
    assert _stop(scaffold.root).returncode == 0
    (scaffold.app / "another.py").write_text("y = 2\n")
    assert "attempt 1/3" in _stop(scaffold.root).stderr


def test_rn705_stop_runs_the_check_when_git_status_fails(tmp_path: Path) -> None:
    scaffold = Scaffold(tmp_path)
    (scaffold.app / ".git" / "index").write_bytes(b"not an index")
    result = _stop(scaffold.root)
    assert result.returncode == 2, result.stderr
    assert scaffold.check_ran


def test_rn705_stop_tail_keeps_the_order_of_the_output(tmp_path: Path) -> None:
    scaffold = Scaffold(tmp_path)
    (scaffold.app / "order.py").write_text(
        "import sys\n"
        "for n in range(3):\n"
        "    print(f'warning {n}', file=sys.stderr, flush=True)\n"
        "print('FAILED test_x', flush=True)\n"
        "sys.exit(1)\n"
    )
    scaffold.configure(
        params="STOP_OUTPUT_LINES = 1",
        command=shlex.join([sys.executable, "order.py"]),
    )
    scaffold.change_app()
    result = _stop(scaffold.root)
    assert result.returncode == 2
    assert "FAILED test_x" in result.stderr
    assert "warning" not in result.stderr


def test_rn705_stop_with_an_unwritable_counter_does_not_block(tmp_path: Path) -> None:
    # A counter that cannot be kept would block every turn at attempt 1.
    scaffold = Scaffold(tmp_path)
    (scaffold.root / ".trama" / "tmp").write_text("not a folder")
    scaffold.change_app()
    result = _stop(scaffold.root)
    assert result.returncode == 0, result.stderr
    assert "Traceback" not in result.stderr
    assert ".trama/tmp" in json.loads(result.stdout)["systemMessage"]


# --- In-place adoption, shell lines and steps (RN-705, RN-811) -------------


class InPlace:
    """A project that adopted Trama in its own repository: ``[app] path = "."``."""

    def __init__(self, tmp_path: Path, app: str) -> None:
        self.root = tmp_path / "project"
        self.control = tmp_path / "control"
        for folder in (self.root / ".trama", self.root / "backend", self.control):
            folder.mkdir(parents=True)
        (self.root / "backend" / "check.py").write_text(CHECK_SCRIPT)
        (self.control / "code").write_text("1")
        (self.control / "lines").write_text("1")
        (self.root / ".trama" / "config.toml").write_text('[app]\npath = "."\n' + app)
        _commit_all(self.root)

    @property
    def check_ran(self) -> bool:
        return (self.control / "ran").exists()


def _script(folder: str, control: Path) -> str:
    return shlex.join([sys.executable, f"{folder}check.py", str(control)])


def test_rn705_stop_runs_check_command_through_the_shell(tmp_path: Path) -> None:
    control = tmp_path / "control"
    line = f"cd backend && {_script('', control)}"
    project = InPlace(tmp_path, f"check_command = {json.dumps(line)}\n")
    (project.root / "README.md").write_text("change\n")
    result = _stop(project.root)
    assert result.returncode == 2, result.stderr
    assert "output line 01" in result.stderr
    assert project.check_ran
    (control / "code").write_text("0")
    assert _stop(project.root).returncode == 0


def test_rn705_stop_check_steps_run_in_order_in_their_folder(
    tmp_path: Path,
) -> None:
    control = tmp_path / "control"
    steps = (
        "[[app.check]]\n"
        f"run = {json.dumps([sys.executable, '-c', 'print(1)'])}\n"
        "[[app.check]]\n"
        f"run = {json.dumps([sys.executable, 'check.py', str(control)])}\n"
        'cwd = "backend"\n'
    )
    project = InPlace(tmp_path, steps)
    (project.root / "README.md").write_text("change\n")
    result = _stop(project.root)
    assert result.returncode == 2, result.stderr
    assert "check.py" in result.stderr
    assert project.check_ran
    (control / "code").write_text("0")
    assert _stop(project.root).returncode == 0


def test_rn705_stop_first_failing_step_stops_the_check(tmp_path: Path) -> None:
    control = tmp_path / "control"
    steps = (
        "[[app.check]]\n"
        f"run = {json.dumps([sys.executable, '-c', 'raise SystemExit(3)'])}\n"
        "[[app.check]]\n"
        f"run = {json.dumps([sys.executable, 'check.py', str(control)])}\n"
        'cwd = "backend"\n'
    )
    project = InPlace(tmp_path, steps)
    (project.root / "README.md").write_text("change\n")
    result = _stop(project.root)
    assert result.returncode == 2, result.stderr
    assert not project.check_ran


@pytest.mark.parametrize(
    "app",
    [
        'check_command = "true"\n[[app.check]]\nrun = ["true"]\n',
        "[[app.check]]\nrun = []\n",
        '[[app.check]]\nrun = "pytest"\n',
        '[[app.check]]\nrun = ["pytest"]\ncwd = 3\n',
    ],
)
def test_rn705_stop_invalid_check_steps_block_without_traceback(
    tmp_path: Path, app: str
) -> None:
    project = InPlace(tmp_path, app)
    (project.root / "README.md").write_text("change\n")
    result = _stop(project.root)
    assert result.returncode == 2, result.stderr
    assert "config.toml" in result.stderr
    assert "Traceback" not in result.stderr


def test_rn705_stop_counter_folder_is_not_a_change(tmp_path: Path) -> None:
    control = tmp_path / "control"
    line = _script("backend/", control)
    project = InPlace(tmp_path, f"check_command = {json.dumps(line)}\n")
    for session in ("s1", "s2", "s3"):
        result = _stop(project.root, session=session)
        assert result.returncode == 0, result.stderr
    assert not project.check_ran
    ignore = project.root / ".trama" / "tmp" / ".gitignore"
    assert ignore.read_text().splitlines()[-1] == "*"
