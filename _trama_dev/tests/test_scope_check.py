"""T-31 (partial): ``trama scope check --staged``, the portable scope guard (RN-708)."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner, Result
from trama.approvals import record_approval
from trama.cli import main

HOOK = Path(__file__).resolve().parents[2] / "hooks" / "scope_guard.py"
APP_PRECOMMIT = HOOK.parents[1] / "templates" / "app-pre-commit-config.yaml"
PLAN_REL = "docs/plans/003-limit.md"
BRANCH = "t-003-1-limit-column"
IN_SCOPE = "services/column_service.py"
TASK_FILES = [f"app/{IN_SCOPE}", "tests/test_column_service.py"]


@pytest.fixture(autouse=True)
def _isolated_git(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in list(os.environ):
        if name.startswith("GIT_"):
            monkeypatch.delenv(name)
    monkeypatch.delenv("TRAMA_AGENT", raising=False)
    monkeypatch.delenv("TRAMA_TEST_BRANCH", raising=False)
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout


def _init_repo(repo: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "config", "user.name", "Test")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "commit.gpgsign", "false")


def _write(path: Path, text: str = "x = 1\n") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _write_plan(root: Path, tasks: dict[str, list[str]], rel: str = PLAN_REL) -> Path:
    doc = {
        "id": "003",
        "title": "Limit cards",
        "tasks": [{"id": task, "files": files} for task, files in tasks.items()],
    }
    plan = root / rel
    _write(plan, "---\n" + yaml.safe_dump(doc, sort_keys=False) + "---\n\n# Plan\n")
    return plan


def _approve(root: Path, rel: str = PLAN_REL, at: str = "") -> Path:
    return record_approval(
        root=root,
        type="plan",
        document=rel,
        approved_by="Test <test@example.com>",
        origin="local",
        at=at or "2026-12-14T16:40:00-03:00",
    )


def _scaffold(root: Path, tasks: dict[str, list[str]] | None = None) -> Path:
    """Scaffold with one approved plan and an app repo on the task branch."""
    _init_repo(root)
    (root / ".trama").mkdir()
    _write_plan(root, tasks or {"T-003-1": TASK_FILES})
    _approve(root)
    app = root / "app"
    _init_repo(app)
    _write(app / "README.md")
    _write(app / "services/old.py")
    _git(app, "add", "-A")
    _git(app, "commit", "-qm", "init")
    _git(app, "checkout", "-qb", BRANCH)
    return app


def _stage(app: Path, *rels: str) -> None:
    for rel in rels:
        _write(app / rel, "y = 2\n")
    _git(app, "add", "--", *rels)


def _check(monkeypatch: pytest.MonkeyPatch, cwd: Path, *args: str) -> Result:
    monkeypatch.chdir(cwd)
    result = CliRunner().invoke(main, ["scope", "check", "--staged", *args])
    assert result.exception is None or isinstance(result.exception, SystemExit), (
        result.exception
    )
    return result


def test_rn708_scope_check_staged_accepts_files_in_plan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = _scaffold(tmp_path)
    # The plan writes one path as "app/..." and the other relative to app/.
    _stage(app, IN_SCOPE, "tests/test_column_service.py")

    result = _check(monkeypatch, app)

    assert result.exit_code == 0, result.output
    assert "T-003-1" in result.stdout


def test_rn708_scope_check_requires_staged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(main, ["scope", "check"])

    assert result.exit_code == 2
    assert "--staged" in result.stderr


def test_rn708_scope_check_accepts_empty_index(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = _scaffold(tmp_path)

    assert _check(monkeypatch, app).exit_code == 0


def test_rn708_scope_check_reads_the_index_git_gives_the_hook(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A partial commit (`git commit -- path`) hands the hook another index.
    app = _scaffold(tmp_path)
    _stage(app, "api/columns.py")
    monkeypatch.setenv("GIT_INDEX_FILE", str(app / ".git" / "next-index.lock"))
    _git(app, "read-tree", "HEAD")

    assert _check(monkeypatch, app).exit_code == 0


def test_rn702_scope_check_staged_rejects_file_outside_plan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = _scaffold(tmp_path)
    _stage(app, IN_SCOPE, "api/columns.py", "api/cards.py")

    result = _check(monkeypatch, app)

    assert result.exit_code == 1
    assert "api/columns.py" in result.stderr
    assert "api/cards.py" in result.stderr
    assert "T-003-1" in result.stderr
    for glob in TASK_FILES:
        assert glob in result.stderr


def test_rn406_scope_check_rejects_suffix_lookalike(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = _scaffold(tmp_path)
    _stage(app, f"vendor/{IN_SCOPE}")

    result = _check(monkeypatch, app)

    assert result.exit_code == 1
    assert f"vendor/{IN_SCOPE}" in result.stderr


def test_rn406_scope_check_accepts_a_listed_path_with_brackets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = _scaffold(tmp_path, {"T-003-1": ["app/pages/[id].tsx"]})
    _stage(app, "pages/[id].tsx")

    assert _check(monkeypatch, app).exit_code == 0
    for lookalike in ["pages/i.tsx", "pages/d.tsx"]:
        _stage(app, lookalike)
        result = _check(monkeypatch, app)
        assert result.exit_code == 1
        assert lookalike in result.stderr
        _git(app, "reset", "-q")


def test_rn406_scope_check_does_not_fold_case(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = _scaffold(tmp_path)
    _stage(app, "services/Column_service.py")
    # As on a platform that folds case, where fnmatch.fnmatch would accept it.
    monkeypatch.setattr(os.path, "normcase", str.lower)

    assert _check(monkeypatch, app).exit_code == 1


def test_rn706_scope_check_escapes_control_characters_in_names(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = _scaffold(tmp_path)
    _stage(app, "api/a\nAllowed: é.py")

    result = _check(monkeypatch, app)

    assert result.exit_code == 1
    assert "  - api/a\\nAllowed: é.py\n" in result.stderr


@pytest.mark.parametrize("change", ["delete", "rename-from", "rename-to"])
def test_rn406_scope_check_rejects_deletion_and_rename_out_of_scope(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, change: str
) -> None:
    app = _scaffold(tmp_path)
    if change == "delete":
        _git(app, "rm", "-q", "services/old.py")
        rejected = "services/old.py"
    elif change == "rename-from":
        (app / "services").mkdir(exist_ok=True)
        _git(app, "mv", "services/old.py", IN_SCOPE)
        rejected = "services/old.py"
    else:
        _stage(app, IN_SCOPE)
        _git(app, "commit", "-qm", "add service")
        _git(app, "mv", IN_SCOPE, "services/renamed.py")
        rejected = "services/renamed.py"

    result = _check(monkeypatch, app)

    assert result.exit_code == 1
    assert rejected in result.stderr


@pytest.mark.parametrize(
    "branch",
    ["support-003-1-x", "x/t-003-1-x", "t-003-1", "t-3-1-x", "T-003-1-x"],
)
def test_rn601_scope_check_accepts_only_the_task_branch_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, branch: str
) -> None:
    app = _scaffold(tmp_path)
    _git(app, "checkout", "-qb", branch)
    _stage(app, IN_SCOPE)

    result = _check(monkeypatch, app)

    assert result.exit_code == 1
    assert branch in result.stderr


@pytest.mark.parametrize("state", ["main", "detached", "no-task"])
def test_rn601_scope_check_blocks_branch_without_task(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, state: str
) -> None:
    app = _scaffold(tmp_path)
    if state == "main":
        _git(app, "checkout", "-q", "main")
    elif state == "detached":
        _git(app, "checkout", "-q", "--detach")
    else:
        _git(app, "checkout", "-qb", "fix-typo")
    _stage(app, IN_SCOPE)
    # The hooks' test override must not decide what a commit guard reads.
    monkeypatch.setenv("TRAMA_TEST_BRANCH", BRANCH)

    result = _check(monkeypatch, app)

    assert result.exit_code == 1
    expected = {"main": "'main'", "detached": "detached", "no-task": "'fix-typo'"}
    assert expected[state] in result.stderr


def test_rn510_scope_check_uses_only_the_branch_task_scope(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = _scaffold(
        tmp_path, {"T-003-1": TASK_FILES, "T-003-2": ["app/api/columns.py"]}
    )
    _stage(app, "api/columns.py", "README.md")

    result = _check(monkeypatch, app)

    assert result.exit_code == 1
    assert "api/columns.py" in result.stderr
    assert "README.md" in result.stderr  # no always-allowed files


def test_rn702_scope_check_blocks_task_without_approval(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = _scaffold(tmp_path)
    _git(app, "checkout", "-qb", "t-003-9-other")
    _stage(app, IN_SCOPE)

    result = _check(monkeypatch, app)

    assert result.exit_code == 1
    assert "no plan approval" in result.stderr.lower()
    assert "T-003-9" in result.stderr


@pytest.mark.parametrize("change", ["edited", "removed"])
def test_rn505_scope_check_blocks_plan_changed_after_approval(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, change: str
) -> None:
    app = _scaffold(tmp_path)
    _stage(app, IN_SCOPE)
    plan = tmp_path / PLAN_REL
    if change == "edited":
        plan.write_text(plan.read_text(encoding="utf-8") + "\nMore.\n", "utf-8")
    else:
        plan.unlink()

    result = _check(monkeypatch, app)

    assert result.exit_code == 1
    assert PLAN_REL in result.stderr
    assert "approved again" in result.stderr


def test_rn505_scope_check_uses_latest_instant(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Two current approvals in two plans. The older one's `at` sorts later as
    # text (18:00Z), the newer one is 19:41Z and must decide.
    app = _scaffold(tmp_path)
    _write_plan(tmp_path, {"T-003-1": ["app/services/limits.py"]}, "docs/plans/004.md")
    _approve(tmp_path, at="2026-12-14T23:00:00+05:00")
    _approve(tmp_path, "docs/plans/004.md", at="2026-12-14T19:41:00+00:00")
    _stage(app, "services/limits.py")

    result = _check(monkeypatch, app)

    assert result.exit_code == 0, result.output


def test_rn505_scope_check_ignores_a_newer_approval_that_is_not_current(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = _scaffold(tmp_path)
    plan = _write_plan(tmp_path, {"T-003-1": ["app/x.py"]}, "docs/plans/004.md")
    _approve(tmp_path, "docs/plans/004.md", at="2026-12-20T00:00:00+00:00")
    plan.unlink()
    _stage(app, IN_SCOPE)

    assert _check(monkeypatch, app).exit_code == 0


def _break(root: Path, how: str) -> None:
    approval = next((root / ".trama" / "approvals").glob("plan-*.json"))
    data = json.loads(approval.read_text(encoding="utf-8"))
    if how == "invalid-json":
        approval.write_text("{not json", encoding="utf-8")
    elif how == "non-utf8-approval":
        approval.write_bytes(b"\xff\xfe\x00")
    elif how == "not-an-object":
        approval.write_text("[]", encoding="utf-8")
    elif how == "bad-scope":
        data["scope_tasks"] = "everything"
        approval.write_text(json.dumps(data), encoding="utf-8")
    elif how == "bad-files":
        data["scope_tasks"] = [{"id": "T-003-1", "files": [1]}]
        approval.write_text(json.dumps(data), encoding="utf-8")
    elif how == "empty-scope":
        data["scope_tasks"] = [{"id": "T-003-1", "files": []}]
        approval.write_text(json.dumps(data), encoding="utf-8")
    elif how == "outside-document":
        data["document"] = str(root / PLAN_REL)
        approval.write_text(json.dumps(data), encoding="utf-8")
    elif how == "non-utf8-plan":
        (root / PLAN_REL).write_bytes(b"\xff\xfe\x00")


@pytest.mark.parametrize(
    "how",
    [
        "invalid-json",
        "non-utf8-approval",
        "not-an-object",
        "bad-scope",
        "bad-files",
        "empty-scope",
        "outside-document",
        "non-utf8-plan",
        "no-trama",
        "no-app-repo",
        "no-git",
        "corrupt-index",
    ],
)
def test_rn706_scope_check_fails_closed_without_traceback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, how: str
) -> None:
    root = tmp_path / "scaffold"
    app = _scaffold(root)
    _stage(app, IN_SCOPE)
    cwd, args = app, []
    if how == "no-trama":
        args = ["--project", str(tmp_path)]
    elif how == "no-app-repo":
        other = tmp_path / "bare-scaffold"
        _init_repo(other)
        (other / ".trama").mkdir()
        (other / "app").mkdir()
        cwd = other
    elif how == "no-git":
        monkeypatch.setenv("PATH", str(tmp_path / "nowhere"))
    elif how == "corrupt-index":
        (app / ".git" / "index").write_bytes(b"garbage")
    else:
        _break(root, how)

    result = _check(monkeypatch, cwd, *args)

    assert result.exit_code == 1
    assert result.stderr.startswith("❌ Scope check:"), result.stderr
    assert "Traceback" not in result.output
    assert "unexpected" not in result.stderr


def test_rn102_scope_check_from_scaffold_root_reads_app_index(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = _scaffold(tmp_path)
    _stage(app, "api/columns.py")
    # As in a hook of the scaffold: git points at the scaffold's own index.
    monkeypatch.setenv("GIT_INDEX_FILE", str(tmp_path / ".git" / "index"))
    monkeypatch.setenv("GIT_DIR", str(tmp_path / ".git"))

    result = _check(monkeypatch, tmp_path)

    assert result.exit_code == 1
    assert "api/columns.py" in result.stderr


def test_rn102_scope_check_in_app_ignores_the_scaffold_git_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A hook of a linked-worktree scaffold that does `cd app && trama ...`.
    app = _scaffold(tmp_path)
    _stage(app, "api/x.py")
    monkeypatch.setenv("GIT_DIR", str(tmp_path / ".git"))

    result = _check(monkeypatch, app)

    assert result.exit_code == 1
    assert "api/x.py" in result.stderr


def test_rn102_scope_check_in_app_ignores_the_scaffold_index(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A scaffold hook gets only GIT_INDEX_FILE from git.
    app = _scaffold(tmp_path)
    _stage(app, IN_SCOPE)
    monkeypatch.setenv("GIT_INDEX_FILE", str(tmp_path / ".git" / "index"))

    result = _check(monkeypatch, app)

    assert result.exit_code == 0, result.output
    assert "1 staged" in result.stdout


@pytest.mark.parametrize("where", ["nested", "unrelated"])
def test_rn102_scope_check_refuses_a_repository_that_is_not_the_app(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, where: str
) -> None:
    root = tmp_path / "scaffold"
    app = _scaffold(root)
    _stage(app, "api/x.py")
    other = app / "vendor/dep" if where == "nested" else tmp_path / "unrelated"
    _init_repo(other)

    result = _check(monkeypatch, other, "--project", str(root))

    assert result.exit_code == 1
    assert "not the app" in result.stderr


def test_rn601_scope_check_reads_a_linked_worktree_of_the_app(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "scaffold"
    app = _scaffold(root)
    _git(app, "checkout", "-q", "main")
    tree = tmp_path / "worktree"
    _git(app, "worktree", "add", "-q", str(tree), BRANCH)
    project = ["--project", str(root)]
    _stage(tree, IN_SCOPE)
    accepted = _check(monkeypatch, tree, *project)
    assert accepted.exit_code == 0, accepted.output
    assert "1 staged" in accepted.stdout

    # What git gives the hook of `git commit -a` there: its git dir and an
    # index of its own, which alone holds the out-of-scope file.
    git_dir = Path(_git(tree, "rev-parse", "--absolute-git-dir").strip())
    index = git_dir / "index.lock"
    index.write_bytes((git_dir / "index").read_bytes())
    monkeypatch.setenv("GIT_DIR", str(git_dir))
    monkeypatch.setenv("GIT_INDEX_FILE", str(index))
    _stage(tree, "api/x.py")
    assert b"api/x.py" not in (git_dir / "index").read_bytes()

    result = _check(monkeypatch, tree, *project)

    assert result.exit_code == 1
    assert "api/x.py" in result.stderr


def test_rn702_scope_check_matches_hook_verdict(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = _scaffold(tmp_path)
    for rel, allowed in [(IN_SCOPE, True), ("api/columns.py", False)]:
        _stage(app, rel)
        cli = _check(monkeypatch, app)
        hook = subprocess.run(
            [sys.executable, str(HOOK)],
            input=json.dumps(
                {
                    "tool_name": "Edit",
                    "tool_input": {"file_path": str(app / rel)},
                    "cwd": str(tmp_path),
                }
            ),
            capture_output=True,
            text=True,
            env={**os.environ, "TRAMA_TEST_BRANCH": BRANCH},
            timeout=30,
            check=False,
        )
        assert (cli.exit_code == 0, hook.returncode == 0) == (allowed, allowed)
        _git(app, "reset", "-q")


def test_rn708_app_precommit_hook_refuses_out_of_scope_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repos = yaml.safe_load(APP_PRECOMMIT.read_text(encoding="utf-8"))["repos"]
    (entry,) = [h["entry"] for r in repos for h in r["hooks"] if "entry" in h]
    args = shlex.split(entry)[1:]
    app = _scaffold(tmp_path)
    monkeypatch.chdir(app)

    _stage(app, IN_SCOPE)
    accepted = CliRunner().invoke(main, args)
    assert accepted.exit_code == 0, accepted.output
    _stage(app, "api/columns.py")
    refused = CliRunner().invoke(main, args)
    assert refused.exit_code == 1
    assert "api/columns.py" in refused.stderr


def _commit(app: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(app), "commit", "-m", "change", *args],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


@pytest.mark.skipif(sys.platform == "win32", reason="the hook is an sh script")
def test_rn708_app_precommit_entry_blocks_a_real_git_commit(tmp_path: Path) -> None:
    repos = yaml.safe_load(APP_PRECOMMIT.read_text(encoding="utf-8"))["repos"]
    (entry,) = [h["entry"] for r in repos for h in r["hooks"] if "entry" in h]
    program, *args = shlex.split(entry)
    assert program == "trama"
    app = _scaffold(tmp_path)
    hooks = app / ".git" / "hooks"
    hook = hooks / "pre-commit"
    # The template's entry, with `trama` run from this interpreter.
    command = " ".join(
        shlex.quote(a) for a in [sys.executable, "-m", "trama.cli", *args]
    )
    _write(hook, f"#!/bin/sh\nexec {command}\n")
    hook.chmod(0o755)
    # A global core.hooksPath would skip the hook written above.
    _git(app, "config", "core.hooksPath", str(hooks))

    def refused(*args: str) -> None:
        head = _git(app, "rev-parse", "HEAD")
        result = _commit(app, *args)
        assert result.returncode != 0
        assert "Scope check" in result.stderr, result.stderr
        assert _git(app, "rev-parse", "HEAD") == head

    _stage(app, "api/columns.py")
    refused()
    _git(app, "reset", "-q")

    _stage(app, IN_SCOPE)
    accepted = _commit(app)
    assert accepted.returncode == 0, accepted.stderr

    _git(app, "rm", "-q", "services/old.py")
    refused()
    _git(app, "reset", "-q", "--hard")

    _write(app / "README.md", "y = 2\n")
    refused("-a")
