#!/usr/bin/env python3
"""Hook: scope_guard - PreToolUse for Edit|Write (T-14).

Prevents edits outside the approved task scope. The scope comes from the
plan approval file (`.trama/approvals/`), recorded by `trama approve plan`:
each task with its `files` permitted.

Only standard library (hooks run in < 200ms on the Trama project, without
depending on the installed package).

The app is ``[app] path`` of ``.trama/config.toml`` (default ``app``). With
``path = "."`` the project adopted Trama in its own repository (RN-811): the
code is what ``[app] code_paths`` matches (all files when it is empty), the
branch is the repository's own, and the guard only acts on a task branch
(``t-NNN-k-...``); on any other branch it lets the edit through, because the
project's own workflow applies there.

Input: JSON via stdin (tool_name, tool_input, cwd, session_id).
Output: exit 0 (allow), 2 (block with message in stderr).
"""

import datetime as _dt
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

try:
    from _project import project_root, real_path
except Exception as exc:  # nosec BLE001  # cannot decide, blocks (RN-706)
    print(f"❌ Scope guard: cannot load its helper ({exc}); blocking.", file=sys.stderr)
    sys.exit(2)

# Patterns that always pass (config, docs of the flow).
ALWAYS_ALLOWED_PATTERNS = [
    r"\.claude/.*",
    r"\.trama/approvals/.*",
    r"\.trama/board\.json",
    r"docs/spec/.*",
    r"docs/plans/.*",
    r"docs/adr/.*",
    r"docs/reviews/.*",
    r"docs/tests/.*",
    r"evals/.*",
    r"README\.md",
    r"CHANGELOG\.md",
    r"pyproject\.toml",
    r"Makefile",
    r"\.gitignore",
    r"\.pre-commit-config\.yaml",
]


class AppConfig:
    """``[app] path`` and ``[app] code_paths`` from ``.trama/config.toml``."""

    def __init__(self, path: str = "app", code_paths: list[str] | None = None) -> None:
        self.path = path.strip().strip("/") or "."
        self.code_paths = code_paths or []

    @property
    def in_place(self) -> bool:
        return self.path == "."


def load_app_config(root: Path) -> AppConfig:
    """Read the app settings; raise ``ValueError`` when the config is unreadable.

    A missing config, or a Python without ``tomllib``, keeps the scaffold
    default ``app``.
    """
    config = root / ".trama" / "config.toml"
    try:
        text = config.read_text(encoding="utf-8")
    except FileNotFoundError:
        return AppConfig()
    try:
        import tomllib  # Python 3.11+
    except ImportError:
        return AppConfig()
    data = tomllib.loads(text)  # ValueError on bad TOML
    app = data.get("app", {})
    if not isinstance(app, dict):
        raise ValueError("[app] must be a table")
    path = app.get("path", "app")
    code_paths = app.get("code_paths", [])
    if not isinstance(path, str):
        raise ValueError("[app] path must be a string")
    if not isinstance(code_paths, list) or not all(
        isinstance(item, str) for item in code_paths
    ):
        raise ValueError("[app] code_paths must be a list of strings")
    return AppConfig(path, code_paths)


def is_code(rel: str, app: AppConfig) -> bool:
    """Whether ``rel`` (relative to the project root) is app code."""
    if not app.in_place:
        return rel.startswith(f"{app.path}/")
    if not app.code_paths:
        return True
    return path_matches_globs(rel, app.code_paths)


def is_always_allowed(file_path: str) -> bool:
    return any(re.match(p, file_path) for p in ALWAYS_ALLOWED_PATTERNS)


def normalize_hash(path: Path) -> str:
    """RN-203 hash, the same steps as ``trama.approvals.normalize_document``.

    Raises ``UnicodeDecodeError`` when the file is not UTF-8, like the CLI, so
    the caller blocks (RN-706).
    """
    raw = path.read_bytes().decode("utf-8")
    lines = raw.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    text = "\n".join(line.rstrip() for line in lines).rstrip("\n") + "\n"
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def get_current_branch(app_dir: Path) -> str | None:
    """The branch of the app's own repository (RN-601, RN-702).

    ``None`` when ``app_dir`` is not the top of a git repository, so a folder
    without its own repository never answers with the scaffold's branch.
    """
    if os.environ.get("TRAMA_TEST_BRANCH"):
        return os.environ["TRAMA_TEST_BRANCH"]
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR")
    }
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel", "--abbrev-ref", "HEAD"],
            cwd=str(app_dir),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
            env=env,
        )
    except (subprocess.SubprocessError, OSError):
        return None
    lines = result.stdout.splitlines()
    if result.returncode != 0 or len(lines) != 2:
        return None
    toplevel, branch = lines
    try:
        if Path(toplevel).resolve() != app_dir.resolve():
            return None
    except OSError:
        return None
    return None if branch in ("", "HEAD") else branch


def extract_task_id_from_branch(branch: str) -> str | None:
    match = re.search(r"[tT]-(\d{1,3}-\d+)", branch)
    return f"T-{match.group(1).upper()}" if match else None


_OLDEST = _dt.datetime.min.replace(tzinfo=_dt.timezone.utc)


def _approval_instant(at: object) -> _dt.datetime:
    """Instant of an approval's ``at`` (RN-505), as ``trama.approvals`` reads it.

    A naive value is read as UTC; a missing or unparsable one sorts oldest.
    """
    if not isinstance(at, str):
        return _OLDEST
    try:
        instant = _dt.datetime.fromisoformat(at)
    except ValueError:
        return _OLDEST
    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=_dt.timezone.utc)
    return instant


def plan_approvals(task_id: str, cwd: str) -> list[dict[str, Any]]:
    """Plan approvals matching the task (or with no task), newest instant first."""
    approvals_dir = Path(cwd) / ".trama" / "approvals"
    if not approvals_dir.exists():
        return []
    candidates: list[tuple[_dt.datetime, dict[str, Any]]] = []
    for file in approvals_dir.glob("plan-*.json"):
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict) or data.get("type") != "plan":
            continue
        if data.get("task") in (None, "", task_id) or _approval_covers(data, task_id):
            candidates.append((_approval_instant(data.get("at")), data))
    candidates.sort(key=lambda item: item[0], reverse=True)
    return [data for _instant, data in candidates]


def approval_is_current(approval: dict[str, Any], cwd: str) -> bool:
    """RN-505: valid while the approved plan exists and its hash still matches."""
    plan_rel = approval.get("document")
    if not isinstance(plan_rel, str) or not plan_rel:
        return False
    root = Path(cwd).resolve()
    plan_path = (root / plan_rel).resolve()
    if not plan_path.is_relative_to(root) or not plan_path.is_file():
        return False
    try:
        return normalize_hash(plan_path) == approval.get("sha256", "")
    except (OSError, UnicodeDecodeError):
        return False


def find_plan_approval(task_id: str, cwd: str) -> dict[str, Any] | None:
    """The latest plan approval for the task whose plan hash matches (RN-505)."""
    for approval in plan_approvals(task_id, cwd):
        if approval_is_current(approval, cwd):
            return approval
    return None


def _approval_covers(approval: dict[str, Any], task_id: str) -> bool:
    return any(t.get("id") == task_id for t in approval.get("scope_tasks", []) or [])


def allowed_globs_for_task(approval: dict[str, Any], task_id: str) -> list[str]:
    """Globs from the task in the approval; fallback: all files in scope."""
    scope = approval.get("scope_tasks") or []
    for task in scope:
        if task.get("id") == task_id:
            return list(task.get("files", []) or [])
    globs: list[str] = []
    for task in scope:
        globs.extend(task.get("files", []) or [])
    return globs


def path_matches_globs(file_path: str, globs: list[str]) -> bool:
    posix = file_path.replace("\\", "/")
    return any(
        fnmatch.fnmatch(posix, g) or fnmatch.fnmatch(posix, f"*/{g}") for g in globs
    )


def main() -> None:
    try:
        input_data = json.load(sys.stdin)
    except json.JSONDecodeError:
        print("❌ Scope guard: Invalid JSON in input", file=sys.stderr)
        sys.exit(2)

    tool_name = input_data.get("tool_name", "")
    tool_input = input_data.get("tool_input", {}) or {}

    if tool_name not in ("Edit", "Write"):
        sys.exit(0)
    file_path = tool_input.get("file_path", "")
    if not file_path:
        sys.exit(0)

    root = project_root(input_data, file_path)
    if root is None:
        sys.exit(0)  # not a Trama project: the plugin stays out of the way
    cwd = str(root)

    # Symlinks and ".." resolved, so "docs/spec/../../app/x.py" is app/x.py.
    try:
        rel = str(real_path(file_path).relative_to(root))
    except ValueError:
        sys.exit(0)
    rel = rel.replace("\\", "/")

    if is_always_allowed(rel):
        sys.exit(0)
    try:
        app = load_app_config(root)
    except ValueError as exc:
        print(f"❌ Scope guard: cannot read .trama/config.toml ({exc}); blocking.", file=sys.stderr)
        sys.exit(2)
    if not is_code(rel, app):
        sys.exit(0)

    app_dir = root if app.in_place else root / app.path
    branch = get_current_branch(app_dir)
    if not branch:
        where = "the repository" if app.in_place else f"{app.path}/ must be its own git repository,"
        print(f"❌ Scope guard: Could not determine the app's branch ({where} on a task branch).", file=sys.stderr)
        sys.exit(2)
    task_id = extract_task_id_from_branch(branch)
    if not task_id and app.in_place:
        sys.exit(0)  # RN-811: outside a task branch the project's workflow applies
    if not task_id:
        print(f"❌ Scope guard: Branch '{branch}' does not follow task pattern (t-NNN-N-name).", file=sys.stderr)
        print("   Create the task branch before editing code in app/.", file=sys.stderr)
        sys.exit(2)

    candidates = plan_approvals(task_id, cwd)
    if not candidates:
        print(f"❌ Scope guard: No valid plan approval for task {task_id}.", file=sys.stderr)
        print("   Approve the plan with: trama approve plan docs/plans/NNN-slug.md", file=sys.stderr)
        sys.exit(2)

    approval = next((a for a in candidates if approval_is_current(a, cwd)), None)
    if approval is None:
        plan_rel = str(candidates[0].get("document") or "docs/plans/NNN-slug.md")
        print(
            f"❌ Scope guard: Plan {plan_rel} was modified or removed after approval (hash mismatch).",
            file=sys.stderr,
        )
        print(f"   Re-approve the plan with: trama approve plan {plan_rel}", file=sys.stderr)
        sys.exit(2)

    allowed = allowed_globs_for_task(approval, task_id)
    if not allowed:
        print("❌ Scope guard: Approval without file scope (re-approve the plan).", file=sys.stderr)
        sys.exit(2)
    if path_matches_globs(rel, allowed):
        sys.exit(0)

    print(f"❌ Scope guard: Edit blocked for '{rel}'.", file=sys.stderr)
    print(f"   Task: {task_id}", file=sys.stderr)
    print("   Allowed files in plan:", file=sys.stderr)
    for glob in sorted(set(allowed)):
        print(f"     - {glob}", file=sys.stderr)
    print("   To edit this file, update the plan and re-approve with trama approve.", file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # nosec BLE001  # cannot decide, blocks (RN-706)
        print(f"❌ Scope guard: unexpected error ({exc}); blocking for security.", file=sys.stderr)
        sys.exit(2)