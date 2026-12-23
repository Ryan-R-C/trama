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
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return False, f"{path} is not valid UTF-8"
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

SECURITY_REVIEWER = "trama-agent:security-reviewer"
SECURITY_ITEMS = range(1, 11)  # RN-607 lists ten items.

_FENCE_OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_INDENTED_ROW = re.compile(r"^(?: {4,}|\t)\s*\|")
_TABLE_ROW = re.compile(r"^ {0,3}\|")
# A numbered row anywhere: with or without the leading pipe, in a quote.
_NUMBERED_ROW = re.compile(
    r"^[ \t]*(?:>[ \t]*)*\|?[ \t]*\*{0,2}[0-9]{1,2}\.?\*{0,2}[ \t]*\|"
)
_REVIEWERS = re.compile(r"^\s*(?:Reviewers|Revisores)\s*:\s*(.*?)\s*$", re.IGNORECASE)
_HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_SECURITY_TITLE = re.compile(r"^(security|segurança|seguranca)\b", re.IGNORECASE)
_ITEM = re.compile(r"\*{0,2}([0-9]{1,2})\.?\*{0,2}")
_SEPARATOR = re.compile(r"^:?-+:?$")

# The report is written in the scaffold's DOCS_LANGUAGE (RN-105), so the
# results accept the English and the Portuguese words.
_PASS = {"pass", "passed", "ok", "passa", "passou", "aprovado", "aprovada"}
_FAIL = {"fail", "failed", "falha", "falhou", "reprovado", "reprovada"}
_NOT_APPLICABLE = {
    "n/a",
    "na",
    "not applicable",
    "não se aplica",
    "nao se aplica",
    "não aplicável",
    "nao aplicavel",
}
_FIX = {"fix"}
_COLUMNS = {
    "#": "#",
    "item": "item",
    "result": "result",
    "resultado": "result",
    "note": "note",
    "nota": "note",
    "reason": "note",
    "motivo": "note",
}


def _unfenced(text: str) -> tuple[list[tuple[int, str]], str]:
    """Lines outside code fences, so an example in a fence never counts.

    Follows CommonMark: a fence closes only with the same character, at
    least as long, and no info string; a backtick fence's info string has
    no backtick. An unclosed fence would hide the rest of the report, so it
    is an error.
    """
    lines: list[tuple[int, str]] = []
    fence: str | None = None
    for number, line in enumerate(text.splitlines()):
        if fence is not None:
            if re.fullmatch(
                rf" {{0,3}}{re.escape(fence[0])}{{{len(fence)},}}\s*", line
            ):
                fence = None
            continue
        opener = _FENCE_OPEN.match(line)
        if opener and not (opener.group(1)[0] == "`" and "`" in opener.group(2)):
            fence = opener.group(1)
            continue
        lines.append((number, line))
    if fence is not None:
        return lines, "the report has a code fence that is never closed"
    return lines, ""


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _word(cell: str) -> str:
    """A cell as a bare word: no emphasis, code marks, final dot or check mark."""
    word = re.sub(r"[`*_]", "", cell).strip()
    word = re.sub(r"\s*(?:✅|✔️|✔)$", "", word).rstrip(".").strip()
    return word.lower()


def _tables(lines: list[tuple[int, str]]) -> list[list[tuple[int, str]]]:
    tables: list[list[tuple[int, str]]] = []
    current: list[tuple[int, str]] = []
    previous = -2
    for number, line in lines:
        if _TABLE_ROW.match(line):
            if current and number != previous + 1:
                tables.append(current)
                current = []
            current.append((number, line))
            previous = number
        elif current:
            tables.append(current)
            current = []
    if current:
        tables.append(current)
    return tables


def _reviewers_ok(lines: list[tuple[int, str]]) -> tuple[bool, str]:
    found = [m.group(1) for _, line in lines if (m := _REVIEWERS.match(line))]
    if not found:
        return False, "the report has no 'Reviewers:' line (RN-606)"
    if len(found) > 1:
        return (
            False,
            f"the report has {len(found)} 'Reviewers:' lines; keep exactly one",
        )
    names = [_word(name) for name in found[0].split(",")]
    if SECURITY_REVIEWER not in names:
        return False, (
            f"the 'Reviewers:' line does not list {SECURITY_REVIEWER}; "
            "the security review is required (RN-606)"
        )
    return True, ""


def _under_security_heading(headings: list[tuple[int, int, str]], line: int) -> bool:
    """Whether the line sits under a security heading or one of its subsections."""
    level = 7
    for number, depth, title in reversed(headings):
        if number >= line or depth >= level:
            continue
        if _SECURITY_TITLE.match(title):
            return True
        level = depth
    return False


def security_layer(text: str) -> tuple[bool, str]:
    """Whether the report proves the security review ran (RN-606, RN-607).

    The report must name `trama-agent:security-reviewer` on its one
    `Reviewers:` line and have, under a security heading, one table with a
    `#` column and a `Result` column that gives one result for each of the
    ten RN-607 items. A failed item blocks; `n/a` needs a reason; `fix` is
    only for item 8, a low or medium vulnerability, and needs a note. Code
    fences are ignored. Fails closed on anything else.
    """
    lines, reason = _unfenced(text)
    if reason:
        return False, reason
    for _, line in lines:
        if "<!--" in line or "<table" in line.lower():
            return False, "the report has HTML comments or tables; use plain markdown"
        if _INDENTED_ROW.match(line):
            return False, f"a table row is indented as code: {line.strip()}"
    ok, reason = _reviewers_ok(lines)
    if not ok:
        return False, reason

    headings = [
        (number, len(m.group(1)), m.group(2))
        for number, line in lines
        if (m := _HEADING.match(line))
    ]
    security_tables = []
    for table in _tables(lines):
        names = [re.sub(r"[`*_]", "", c).strip().lower() for c in _cells(table[0][1])]
        if "#" in names:
            security_tables.append((table, names))
    if not security_tables:
        return False, "the report has no security section (RN-606)"
    if len(security_tables) > 1:
        return False, "the report has more than one security table; keep exactly one"
    table, names = security_tables[0]
    roles = [_COLUMNS.get(name) for name in names]
    if sorted(r or "" for r in roles) != ["#", "item", "note", "result"]:
        return False, (
            "the security table needs exactly the columns # | Item | Result | Note "
            f"(or Resultado | Nota); found {' | '.join(names)}"
        )
    table_lines = {number for number, _ in table}
    for number, line in lines:
        if number not in table_lines and _NUMBERED_ROW.match(line):
            return (
                False,
                f"a numbered row sits outside the security table: {line.strip()}",
            )
    if not _under_security_heading(headings, table[0][0]):
        return False, (
            "the security table is not under a security heading "
            "('## Security' or '## Segurança') (RN-606)"
        )

    item_col = roles.index("#")
    result_col = roles.index("result")
    note_cols = [roles.index("note")]

    seen: set[int] = set()
    for _, row in table[1:]:
        cells = _cells(row)
        if all(_SEPARATOR.match(c.replace(" ", "")) for c in cells if c):
            continue
        if len(cells) != len(names):
            return False, (
                f"security row has {len(cells)} cells, the header has "
                f"{len(names)}: {row.strip()}"
            )
        match = _ITEM.fullmatch(cells[item_col])
        if not match:
            return False, f"security row without an item number 1 to 10: {row.strip()}"
        item = int(match.group(1))
        if item not in SECURITY_ITEMS:
            return False, f"the security section has an item {item}; RN-607 has 1 to 10"
        if item in seen:
            return False, f"the security section lists item {item} more than once"
        seen.add(item)
        result = _word(cells[result_col])
        note = " ".join(cells[i] for i in note_cols)
        has_note = any(ch.isalpha() for ch in note)
        if result in _PASS:
            continue
        if result in _FAIL:
            return False, f"security item {item} failed; a failed item is a BLOCKER"
        if result in _NOT_APPLICABLE:
            if not has_note:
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
            if not has_note:
                return (
                    False,
                    "security item 8 is FIX without a note on the vulnerability",
                )
            continue
        return False, (
            f"security item {item} has result '{cells[result_col]}'; "
            "use pass, fail, n/a (with a reason) or fix (item 8 only)"
        )
    missing = [str(i) for i in SECURITY_ITEMS if i not in seen]
    if missing:
        return False, (
            f"the security section is missing item(s) {', '.join(missing)} of RN-607"
        )
    return True, "security review recorded"
