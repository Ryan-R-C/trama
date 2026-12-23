"""T-23: the deterministic half of `trama-revisar`.

Judging the code is the job of the `trama-agent:architecture-reviewer` and
`trama-agent:security-reviewer` subagents, driven by the `trama-agent:review` skill
(RN-606). The CLI only does what must not depend on a model:

- `task_diff` hands the reviewers the diff of the task's branch, and fails
  closed when the branch is not the task's or the diff is empty (RN-706);
- `review_verdict` reads the consolidated report and says whether it
  allows publishing: only an explicit approval with no open blocking
  finding, signed by the security reviewer and with a result for each
  item of the security checklist, does (RN-606, RN-607).
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path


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


class ReviewInputError(Exception):
    """The diff to review could not be read or is empty (RN-706: fail closed)."""


def review_repo(root: Path) -> Path:
    """Repository that holds the code under review.

    The app lives in the scaffold's `app/` folder with its own git (RN-102),
    and the scaffold ignores that folder, so the diff must come from there.
    """
    app = root / "app"
    return app if (app / ".git").exists() else root


def _run_git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, check=False
    )


def git_diff(root: Path, branch: str) -> str:
    """Return the diff of the current branch against its merge base with main.

    Raises ReviewInputError when the diff cannot be computed or is empty, so
    a review never approves code it did not read (RN-706).
    """
    repo = review_repo(root)
    base = ""
    for trunk in ("main", "master"):
        base = _run_git(repo, "merge-base", "HEAD", trunk).stdout.strip()
        if base:
            break
    if not base:
        raise ReviewInputError(f"No merge base with main in {repo}")
    pathspec = [] if repo != root else ["--", "app/"]
    result = _run_git(repo, "diff", base, "HEAD", *pathspec)
    if result.returncode != 0:
        raise ReviewInputError(f"Could not compute diff: {result.stderr.strip()}")
    if not result.stdout.strip():
        raise ReviewInputError(
            f"Empty diff on branch '{branch}' in {repo}. "
            "Commit the changes on the task branch first; "
            "uncommitted changes are not reviewed."
        )
    return result.stdout


def task_diff(task_id: str, root: Path = Path(".")) -> str:
    """Diff of the task's branch, for the reviewers to read.

    Raises ReviewInputError when the current branch cannot be read, belongs
    to another task, or has nothing to review.
    """
    root = Path(root).resolve()
    branch = get_current_branch(review_repo(root))
    if not branch:
        raise ReviewInputError("Could not determine the current branch")
    inferred = task_id_from_branch(branch)
    expected = task_id_from_branch(task_id.lower()) or task_id
    if inferred != expected:
        raise ReviewInputError(f"Branch '{branch}' is not the branch of task {task_id}")
    return git_diff(root, branch)


# Spec section 2.5 names the levels BLOCKER, FIX and SUGGESTION. Older
# Portuguese spellings still block, so a report never passes by its wording.
BLOCKING_LEVELS = ("blocker", "block", "bloqueia")

_VERDICT = re.compile(r"^\s*VERDICT:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)


def report_path(task_id: str, root: Path = Path(".")) -> Path:
    return Path(root) / "docs" / "reviews" / f"{task_id}.md"


def review_verdict(task_id: str, root: Path = Path(".")) -> tuple[bool, str]:
    """Whether the consolidated review lets the task be published.

    Fails closed: a missing report, a report without a VERDICT line, a
    verdict other than approved, or any findings-table row whose level is
    blocking all keep the task from being published.
    """
    path = report_path(task_id, root)
    if not path.exists():
        return False, f"No review report at {path}"
    text = path.read_text(encoding="utf-8")
    verdicts = _VERDICT.findall(text)
    if not verdicts:
        return False, f"{path} has no 'VERDICT:' line"
    if len(verdicts) > 1:
        return False, f"{path} has {len(verdicts)} 'VERDICT:' lines; keep exactly one"
    if not verdicts[0].lower().startswith("approved"):
        return False, f"Verdict is '{verdicts[0]}'"
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [
            c.strip().strip("*").strip().lower()
            for c in line.strip().strip("|").split("|")
        ]
        # Any column: a level written in another column still blocks.
        if any(cell in BLOCKING_LEVELS for cell in cells):
            return False, f"Open blocking finding: {line.strip()}"
    ok, reason = security_layer(text)
    if not ok:
        return False, f"{path}: {reason}"
    return True, "approved for PR"


# --- RN-606/RN-607: the security review is a required layer -----------------

SECURITY_REVIEWER = "security-reviewer"
SECURITY_ITEMS = range(1, 11)  # RN-607 lists ten items.

_REVIEWERS = re.compile(
    r"^\s*(?:Reviewers|Revisores)\s*:\s*(.*?)\s*$", re.IGNORECASE | re.MULTILINE
)
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
_SECURITY_TITLE = re.compile(r"^(security|segurança|seguranca)\b", re.IGNORECASE)

# The report is written in the scaffold's DOCS_LANGUAGE (RN-105), so the
# results accept the English and the Portuguese words.
_PASS = {"pass", "ok", "passa", "passou"}
_FAIL = {"fail", "falha", "falhou"}
_NOT_APPLICABLE = {"n/a", "na", "not applicable", "não se aplica", "nao se aplica"}
_FIX = {"fix"}


def _security_section(text: str) -> list[str] | None:
    """Lines under the security heading, up to the next heading of its level."""
    lines = text.splitlines()
    for start, line in enumerate(lines):
        heading = _HEADING.match(line)
        if not heading or not _SECURITY_TITLE.match(heading.group(2)):
            continue
        level = len(heading.group(1))
        section: list[str] = []
        for following in lines[start + 1 :]:
            nxt = _HEADING.match(following)
            if nxt and len(nxt.group(1)) <= level:
                break
            section.append(following)
        return section
    return None


def security_layer(text: str) -> tuple[bool, str]:
    """Whether the report proves the security review ran (RN-606, RN-607).

    The report must list the security reviewer on its `Reviewers:` line and
    have a security section with a table `| # | Item | Result | Note |` that
    gives one result for each of the ten RN-607 items. A failed item blocks;
    `n/a` needs a reason; `fix` is only for item 8, a low or medium
    vulnerability in a dependency. Fails closed on anything else.
    """
    reviewers = _REVIEWERS.findall(text)
    if not reviewers:
        return False, "the report has no 'Reviewers:' line (RN-606)"
    if not any(SECURITY_REVIEWER in line for line in reviewers):
        return False, (
            f"the 'Reviewers:' line does not list trama-agent:{SECURITY_REVIEWER}; "
            "the security review is required (RN-606)"
        )
    section = _security_section(text)
    if section is None:
        return False, "the report has no security section (RN-606)"
    seen: set[int] = set()
    for line in section:
        if not line.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cells or not cells[0].isdigit():
            continue
        item = int(cells[0])
        if item not in SECURITY_ITEMS:
            return False, f"the security section has an item {item}; RN-607 has 1 to 10"
        if item in seen:
            return False, f"the security section lists item {item} more than once"
        seen.add(item)
        result = cells[2].strip("*").strip().lower() if len(cells) > 2 else ""
        note = " ".join(cells[3:]).strip()
        if result in _PASS:
            continue
        if result in _FAIL:
            return False, f"security item {item} failed; a failed item is a BLOCKER"
        if result in _NOT_APPLICABLE:
            if not note:
                return False, (
                    f"security item {item} is marked not applicable without a reason"
                )
            continue
        if result in _FIX:
            if item != 8:
                return False, (
                    f"security item {item} is FIX, but only item 8 (a low or "
                    "medium vulnerability) can be FIX; a failed item is a BLOCKER"
                )
            continue
        return False, (
            f"security item {item} has result '{cells[2] if len(cells) > 2 else ''}'; "
            "use pass, fail, n/a (with a reason) or fix (item 8 only)"
        )
    missing = [str(i) for i in SECURITY_ITEMS if i not in seen]
    if missing:
        return False, (
            f"the security section is missing item(s) {', '.join(missing)} of RN-607"
        )
    return True, "security review recorded"
