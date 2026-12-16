"""T-23: trama review - task review engine.

Provides `review_task` that examines a task's branch diff and
produces a findings report classified by level:
  - block: violates RN, MVC or security
  - fix: probable bug
  - suggestion: optional improvement
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import click


def get_current_branch(root: Path) -> str | None:
    """Discover the current branch of the repository."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip() or None
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def task_id_from_branch(branch: str) -> str | None:
    """Extract the task ID from a branch name like 't-003-2-...'.

    Handles lowercase 't' prefix and returns uppercase 'T-NNN-N' format.
    """
    if not branch:
        return None
    parts = branch.split("-")
    if len(parts) >= 2 and parts[0] == "t" and parts[1].isdigit():
        return f"T-{parts[1].zfill(3)}-{parts[2] if len(parts) > 2 else '1'}"
    return None


def git_diff(root: Path, branch: str) -> str:
    """Return diff between branch and merge base."""
    try:
        base = subprocess.run(
            ["git", "merge-base", "HEAD", "main"],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        ).stdout.strip()
        if not base:
            base = subprocess.run(
                ["git", "merge-base", "HEAD", "master"],
                cwd=root,
                capture_output=True,
                text=True,
                check=False,
            ).stdout.strip()
        if base:
            result = subprocess.run(
                ["git", "diff", base, "HEAD", "--", "app/"],
                cwd=root,
                capture_output=True,
                text=True,
                check=True,
            )
            return result.stdout
        result = subprocess.run(
            ["git", "diff", "--", "app/"],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout
    except subprocess.CalledProcessError as exc:
        return f"Error calculating diff: {exc.stderr}"


# --- Security and architecture rules (read-only, does not modify code) ---

_SQL_TEXT_PATTERNS = [
    "execute(",
    "cursor.execute(",
    "text(",
    "query(",
]


def _has_sql_via_string(text: str) -> bool:
    lower = text.lower()
    return any(p in lower for p in _SQL_TEXT_PATTERNS) and any(
        kw in lower for kw in ["select", "insert", "update", "delete", "drop"]
    )


def _has_secret_log(text: str) -> bool:
    lower = text.lower()
    return any(kw in lower for kw in ["secret", "password", "token", "api_key"])


def review_diff(diff_text: str) -> list[dict]:
    """Analyze diff and return a list of findings.

    Each finding is a dict: {level, file, line, description, action}
    """
    findings: list[dict] = []
    current_file = None

    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:]
            continue
        if line.startswith("@@"):
            continue

        if current_file is None:
            continue

        if line.startswith("+") and not line.startswith("+++"):
            content = line[1:]

            # Security: SQL built from user input
            if _has_sql_via_string(content):
                findings.append(
                    {
                        "level": "block",
                        "file": current_file,
                        "line": "-",
                        "description": "SQL built via string concatenation or free text (injection risk)",
                        "action": "Use ORM parameters or prepared statements",
                    }
                )

            # Security: secret in log
            if _has_secret_log(content) and any(
                kw in content.lower() for kw in ["print", "log", "logger", "debug"]
            ):
                findings.append(
                    {
                        "level": "block",
                        "file": current_file,
                        "line": "-",
                        "description": "Potential secret leak in log/print",
                        "action": "Remove sensitive data from output",
                    }
                )

            # Architecture: service importing FastAPI
            if "fastapi" in content.lower() and any(
                p in current_file for p in ["/services/", "/repositories/", "/models/"]
            ):
                findings.append(
                    {
                        "level": "fix",
                        "file": current_file,
                        "line": "-",
                        "description": "Service/repo/model imports FastAPI (MVC violation)",
                        "action": "Move FastAPI logic to controller",
                    }
                )

    return findings


def review_task(task_id: str, root: Path = Path(".")) -> Path:
    """Review a task's branch and write docs/reviews/<ID>.md."""
    root = Path(root).resolve()
    branch = get_current_branch(root)

    if not branch:
        click.echo("❌ Could not determine current branch", err=True)
        raise SystemExit(1)

    inferred = task_id_from_branch(branch)
    if inferred and inferred != task_id:
        click.echo(
            f"⚠️  Branch '{branch}' appears to be task {inferred}, not {task_id}",
            err=True,
        )

    diff_text = git_diff(root, branch)
    findings = review_diff(diff_text)

    # Classify
    blocks = [f for f in findings if f["level"] == "block"]
    fixes = [f for f in findings if f["level"] == "fix"]

    if blocks:
        verdict = "blocked"
    elif fixes:
        verdict = "approved with reservations"
    else:
        verdict = "approved"

    # Write report
    reviews_dir = root / "docs" / "reviews"
    reviews_dir.mkdir(parents=True, exist_ok=True)
    report_path = reviews_dir / f"{task_id}.md"

    lines: list[str] = []
    lines.append(f"# Review of {task_id}")
    lines.append("")
    lines.append(f"Branch: {branch}")
    lines.append(f"Verdict: {verdict}")
    lines.append("")

    if findings:
        lines.append("## Findings")
        lines.append("")
        for f in findings:
            lines.append(f"- **{f['level']}** — {f['file']}:{f['line']}")
            lines.append(f"  - {f['description']}")
            lines.append(f"  - Action: {f['action']}")
    else:
        lines.append("## Findings")
        lines.append("")
        lines.append("No critical findings found.")

    lines.append("")
    lines.append("---")
    lines.append("Security checklist applied:")
    lines.append("- [ ] Input validated in views (Pydantic schemas)")
    lines.append("- [ ] Authorization checked in service")
    lines.append("- [ ] SQL only with parameters (no concatenation)")
    lines.append("- [ ] No secrets in logs/errors/responses")
    lines.append("- [ ] Errors without stack trace for client")
    lines.append("- [ ] New dependency justified")

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    click.echo(f"✅ review recorded: {report_path}")
    return report_path
