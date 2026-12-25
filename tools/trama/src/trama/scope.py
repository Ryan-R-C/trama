"""T-31: the portable scope guard behind ``trama scope check --staged`` (RN-708).

The app's pre-commit and CI run it, so a commit outside the task's scope fails
with any tool, including those without hooks. Whatever it cannot read raises
``ScopeError``: the check fails closed (RN-706).
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from trama.approvals import (
    APPROVALS_DIR,
    _approval_instant,
    compute_document_hash,
    document_inside_root,
)

# Variables that tie git to one repository. They are dropped before reading a
# repository other than the one git set them for.
_GIT_REPO_VARIABLES = (
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_DIR",
    "GIT_INDEX_FILE",
    "GIT_NAMESPACE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_PREFIX",
    "GIT_WORK_TREE",
)


class ScopeError(Exception):
    """The scope cannot be checked, so the commit is refused."""


@dataclass(frozen=True)
class ScopeResult:
    """Outcome of a check; ``task`` is empty when nothing is staged."""

    staged: list[str]
    task: str = ""
    allowed: tuple[str, ...] = ()
    rejected: tuple[str, ...] = ()


def find_project(start: Path) -> Path:
    """``start`` or its nearest ancestor that has ``.trama/``."""
    resolved = start.resolve()
    for folder in (resolved, *resolved.parents):
        if (folder / ".trama").is_dir():
            return folder
    raise ScopeError(f"no Trama project (.trama/) at or above {resolved}")


def _git(repo: Path, env: Mapping[str, str], *args: str) -> bytes:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=repo,
            env=dict(env),
            capture_output=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ScopeError(f"cannot run git in {repo}: {exc}") from exc
    if result.returncode != 0:
        reason = result.stderr.decode("utf-8", errors="replace").strip()
        raise ScopeError(f"git {args[0]} failed in {repo}: {reason}")
    return result.stdout


def _toplevel(folder: Path, env: Mapping[str, str]) -> Path:
    out = _git(folder, env, "rev-parse", "--show-toplevel")
    return Path(os.fsdecode(out.rstrip(b"\r\n"))).resolve()


def _git_dir(folder: Path, env: Mapping[str, str], which: str) -> Path:
    """``--git-common-dir`` or ``--absolute-git-dir`` of ``folder``, resolved."""
    out = _git(folder, env, "rev-parse", which)
    return (folder / os.fsdecode(out.rstrip(b"\r\n"))).resolve()


def _is_scaffold_index(project: Path, repo: Path, env: Mapping[str, str]) -> bool:
    """True if ``GIT_INDEX_FILE`` is one of the scaffold's own index files."""
    index = os.environ.get("GIT_INDEX_FILE")
    if not index or not (project / ".git").exists():
        return False
    scaffold = _git_dir(project, env, "--git-common-dir")
    return (repo / index).resolve().is_relative_to(scaffold)


def app_repository(project: Path, cwd: Path) -> tuple[Path, dict[str, str]]:
    """The app worktree to read and the environment to read it with (RN-102).

    The app is always ``<project>/app``. The current folder may be in the
    scaffold, which reads ``<project>/app``, or in a worktree of the app,
    linked ones included, which reads that worktree. Any other repository is
    refused. What git gave the hook (a commit may use its own index) is kept
    only when it belongs to the worktree read.
    """
    clean = {k: v for k, v in os.environ.items() if k not in _GIT_REPO_VARIABLES}
    app = project / "app"
    if not app.is_dir() or _toplevel(app, clean) != app.resolve():
        raise ScopeError(f"no app repository at {app}")
    here = _toplevel(cwd, clean)
    if here == project:
        return app, clean
    common = "--git-common-dir"
    if _git_dir(here, clean, common) != _git_dir(app, clean, common):
        raise ScopeError(f"the repository at {here} is not the app at {app}")
    hook = dict(os.environ)
    own = "--absolute-git-dir"
    if _git_dir(here, hook, own) != _git_dir(here, clean, own):
        return here, clean
    if _is_scaffold_index(project, here, clean):
        return here, clean
    return here, hook


def staged_paths(repo: Path, env: Mapping[str, str]) -> list[str]:
    """Paths the next commit changes, deletions and both rename sides included."""
    out = _git(
        repo,
        env,
        "diff",
        "--cached",
        "--name-only",
        "--no-renames",
        "--no-relative",
        "--ignore-submodules=none",
        "-z",
    )
    return [os.fsdecode(path) for path in out.split(b"\0") if path]


def task_from_branch(branch: str) -> str:
    """Task of a ``t-NNN-k-<slug>`` branch; no other name counts (RN-601)."""
    if not branch:
        raise ScopeError("the app is on a detached HEAD, not on a task branch")
    match = re.fullmatch(r"t-([0-9]{3}-[0-9]+)-.+", branch)
    if not match:
        raise ScopeError(
            f"branch '{branch}' names no task; work on a t-NNN-k-<slug> branch"
        )
    return f"T-{match.group(1)}"


def _task_files(approval: Path, data: object, task: str) -> list[str] | None:
    """``files`` of the task in one approval; None if it does not cover it."""
    if not isinstance(data, dict):
        raise ScopeError(f"invalid approval {approval.name}: not a JSON object")
    scope = data.get("scope_tasks") or []
    if data.get("type") != "plan":
        return None
    if not isinstance(scope, list) or not all(isinstance(t, dict) for t in scope):
        raise ScopeError(f"invalid approval {approval.name}: bad scope_tasks")
    for entry in scope:
        if entry.get("id") != task:
            continue
        files = entry.get("files")
        if not isinstance(files, list) or not all(isinstance(f, str) for f in files):
            raise ScopeError(f"invalid approval {approval.name}: bad files")
        return files
    return None


def _is_current(project: Path, data: dict) -> bool:
    """RN-505: the approved plan is in the project and its hash still matches."""
    document = data.get("document")
    if not isinstance(document, str) or not document:
        return False
    plan = document_inside_root(project, document)
    if plan is None or not plan.is_file():
        return False
    try:
        return compute_document_hash(plan) == data.get("sha256")
    except (OSError, UnicodeError) as exc:
        raise ScopeError(f"cannot read the plan {document}: {exc}") from exc


def scope_for_task(project: Path, task: str) -> list[str]:
    """The task's files in its latest current plan approval (RN-505, RN-510)."""
    candidates: list[tuple[dict, list[str]]] = []
    for approval in sorted((project / APPROVALS_DIR).glob("plan-*.json")):
        try:
            data = json.loads(approval.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ScopeError(f"cannot read approval {approval.name}: {exc}") from exc
        files = _task_files(approval, data, task)
        if files is not None:
            candidates.append((data, files))
    if not candidates:
        raise ScopeError(
            f"no plan approval covers task {task}; a human must approve its plan"
        )
    candidates.sort(key=lambda c: _approval_instant(c[0].get("at")), reverse=True)
    for data, files in candidates:
        if _is_current(project, data):
            if not files:
                raise ScopeError(f"the approval gives task {task} no files")
            return files
    plan = candidates[0][0].get("document") or "of the task"
    raise ScopeError(
        f"the plan {plan} changed or was removed after approval; "
        "it must be approved again"
    )


def in_scope(path: str, globs: list[str]) -> bool:
    """True if the app path is one the task lists (RN-406).

    ``[`` is literal, so ``[id].tsx`` names that file only. Case counts.

    DEFAULT (to review): ``*`` crosses ``/``. RN-406 makes ``files`` relative
    to ``app/``, but plans also write them as ``app/...``, so both forms are
    accepted.
    """
    return any(
        fnmatch.fnmatchcase(name, glob.replace("[", "[[]"))
        for name in (path, f"app/{path}")
        for glob in globs
    )


def check_staged(project: Path, cwd: Path) -> ScopeResult:
    """Check the app's staged paths against the scope of its branch's task."""
    repo, env = app_repository(project, cwd)
    staged = staged_paths(repo, env)
    if not staged:
        return ScopeResult(staged=[])
    branch = _git(repo, env, "branch", "--show-current")
    task = task_from_branch(os.fsdecode(branch).strip())
    allowed = scope_for_task(project, task)
    return ScopeResult(
        staged=staged,
        task=task,
        allowed=tuple(sorted(set(allowed))),
        rejected=tuple(p for p in staged if not in_scope(p, allowed)),
    )
