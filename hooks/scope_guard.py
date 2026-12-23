#!/usr/bin/env python3
"""Hook: scope_guard - PreToolUse for Edit|Write (T-14).

Prevents edits outside the approved task scope. The scope comes from the
plan approval file (`.trama/approvals/`), recorded by `trama approve plan`:
each task with its `files` permitted.

Only standard library (hooks run in < 200ms on the Trama project, without
depending on the installed package).

Input: JSON via stdin (tool_name, tool_input, cwd, session_id).
Output: exit 0 (allow), 2 (block with message in stderr).
"""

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


def is_always_allowed(file_path: str) -> bool:
    return any(re.match(p, file_path) for p in ALWAYS_ALLOWED_PATTERNS)


def normalize_hash(path: Path) -> str:
    """SHA-256 hash normalized (LF, no trailing spaces on lines)."""
    raw = path.read_bytes().decode("utf-8", errors="replace")
    raw = raw.replace("\r\n", "\n").replace("\r", "\n")
    normalized = "\n".join(line.rstrip() for line in raw.splitlines())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def get_current_branch(cwd: str) -> str | None:
    if os.environ.get("TRAMA_TEST_BRANCH"):
        return os.environ["TRAMA_TEST_BRANCH"]
    try:
        result = subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if result.returncode == 0:
            branch = result.stdout.strip()
            return branch or None
    except (subprocess.SubprocessError, OSError):
        pass
    return None


def extract_task_id_from_branch(branch: str) -> str | None:
    match = re.search(r"[tT]-(\d{1,3}-\d+)", branch)
    return f"T-{match.group(1).upper()}" if match else None


def find_plan_approval(task_id: str, cwd: str) -> dict[str, Any] | None:
    """Find latest plan approval matching the task (or with no task)."""
    approvals_dir = Path(cwd) / ".trama" / "approvals"
    if not approvals_dir.exists():
        return None
    candidates: list[tuple[str, dict[str, Any]]] = []
    for file in approvals_dir.glob("plan-*.json"):
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if data.get("type") != "plan":
            continue
        if data.get("task") in (None, "", task_id) or _approval_covers(data, task_id):
            candidates.append((str(data.get("at", "")), data))
    if not candidates:
        return None
    candidates.sort(key=lambda item: item[0], reverse=True)
    return candidates[0][1]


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
    if not rel.startswith("app/"):
        sys.exit(0)

    branch = get_current_branch(cwd)
    if not branch:
        print("❌ Scope guard: Could not determine current branch.", file=sys.stderr)
        sys.exit(2)
    task_id = extract_task_id_from_branch(branch)
    if not task_id:
        print(f"❌ Scope guard: Branch '{branch}' does not follow task pattern (t-NNN-N-name).", file=sys.stderr)
        print("   Create the task branch before editing code in app/.", file=sys.stderr)
        sys.exit(2)

    approval = find_plan_approval(task_id, cwd)
    if not approval:
        print(f"❌ Scope guard: No valid plan approval for task {task_id}.", file=sys.stderr)
        print("   Approve the plan with: trama approve plan docs/plans/NNN-slug.md", file=sys.stderr)
        sys.exit(2)

    plan_rel = approval.get("document", "")
    if plan_rel:
        plan_path = Path(cwd) / plan_rel
        if plan_path.exists() and normalize_hash(plan_path) != approval.get("sha256", ""):
            print("❌ Scope guard: Plan was modified after approval (hash mismatch).", file=sys.stderr)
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