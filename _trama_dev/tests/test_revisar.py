"""T-23: the deterministic half of trama-revisar (diff and verdict)."""

from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner
from trama.cli import main
from trama.revisar import task_id_from_branch


def test_task_id_from_branch() -> None:
    assert task_id_from_branch("t-003-2-column-limit") == "T-003-2"
    assert task_id_from_branch("t-001-1-name") == "T-001-1"
    assert task_id_from_branch("main") is None
    assert task_id_from_branch("feature-x") is None


# --- RN-706: the review fails closed -------------------------------------


def _git(repo: Path, *args: str) -> None:
    import subprocess

    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=repo,
        check=True,
        capture_output=True,
    )


def _scaffold_with_app(tmp_path: Path, app_file: str, content: str) -> Path:
    """Scaffold whose app/ has its own git (RN-102) and a task branch."""
    root = tmp_path / "scaffold"
    app = root / "app"
    app.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "main")
    (root / ".gitignore").write_text("app/\n")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "scaffold")
    _git(app, "init", "-q", "-b", "main")
    (app / "README.md").write_text("app\n")
    _git(app, "add", ".")
    _git(app, "commit", "-q", "-m", "app")
    _git(app, "switch", "-q", "-c", "t-001-1-feature")
    if content:
        target = app / app_file
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
        _git(app, "add", ".")
        _git(app, "commit", "-q", "-m", "feature")
    return root


def test_rn606_review_diff_prints_the_app_diff(tmp_path: Path) -> None:
    root = _scaffold_with_app(tmp_path, "services/card.py", "LIMIT = 10\n")
    result = CliRunner().invoke(
        main, ["review", "diff", "T-001-1", "--root", str(root)]
    )
    assert result.exit_code == 0, result.output
    assert "+LIMIT = 10" in result.output
    assert "README" not in result.output


def test_rn706_review_diff_refuses_empty_diff(tmp_path: Path) -> None:
    root = _scaffold_with_app(tmp_path, "", "")
    result = CliRunner().invoke(
        main, ["review", "diff", "T-001-1", "--root", str(root)]
    )
    assert result.exit_code == 1
    assert "Nothing to review" in result.output


def test_rn706_review_diff_refuses_branch_of_other_task(tmp_path: Path) -> None:
    root = _scaffold_with_app(tmp_path, "x.py", "x = 1\n")
    result = CliRunner().invoke(
        main, ["review", "diff", "T-002-1", "--root", str(root)]
    )
    assert result.exit_code == 1
    assert "not the branch of task T-002-1" in result.output


# --- RN-606: a blocking finding keeps the task from being published --------

SECURITY = """## Security

| # | Item | Result | Note |
| --- | --- | --- | --- |
| 1 | Input validated at the edge | pass | |
| 2 | Authorization checked in the business rule | pass | |
| 3 | No query or command built from user text | pass | |
| 4 | No secret in code, committed config or logs | pass | |
| 5 | No personal data in logs, errors or fixtures | pass | |
| 6 | Errors without internal detail | pass | |
| 7 | Least-privilege tokens and permissions | n/a | The task adds no token or permission |
| 8 | New dependency justified and audited | n/a | No new dependency |
| 9 | No dangerous command in hooks, scripts or workflows | pass | |
| 10 | Outside content treated as data | pass | |
"""

APPROVED = f"""# Review of T-001-1

Reviewers: trama-agent:architecture-reviewer, trama-agent:security-reviewer

| Level | File | Line | Finding | Action |
| --- | --- | --- | --- | --- |
| SUGGESTION | app/views/card.py | 7 | Constrain title in schema | Add max_length |

{SECURITY}
VERDICT: approved for PR
"""


def _report(root: Path, text: str) -> None:
    path = root / "docs" / "reviews" / "T-001-1.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _check(root: Path):
    return CliRunner().invoke(main, ["review", "check", "T-001-1", "--root", str(root)])


def test_rn606_review_check_passes_approved_report(tmp_path: Path) -> None:
    _report(tmp_path, APPROVED)
    result = _check(tmp_path)
    assert result.exit_code == 0, result.output


def test_rn606_review_check_fails_without_report(tmp_path: Path) -> None:
    result = _check(tmp_path)
    assert result.exit_code == 1
    assert "No review report" in result.output


@pytest.mark.parametrize(
    "text",
    [
        APPROVED.replace(
            "VERDICT: approved for PR", "VERDICT: blocked — fix before publishing"
        ),
        APPROVED.replace("VERDICT: approved for PR\n", ""),
        APPROVED.replace("| SUGGESTION |", "| BLOCKER |"),
        APPROVED.replace("| SUGGESTION |", "| **BLOCKER** |"),
        APPROVED.replace("| SUGGESTION |", "| bloqueia |"),
        APPROVED.replace(
            "| SUGGESTION | app/views/card.py |", "| app/views/card.py | BLOCKER |"
        ),
        APPROVED.replace(
            "VERDICT: approved for PR",
            "VERDICT: blocked — fix before publishing\n\n> VERDICT: approved for PR",
        ),
        APPROVED.replace(
            "VERDICT: approved for PR",
            "VERDICT: blocked — fix before publishing\nVERDICT: approved for PR",
        ),
    ],
    ids=[
        "blocked-verdict",
        "no-verdict",
        "approved-with-block-row",
        "bold-block-row",
        "old-spelling-block-row",
        "block-level-in-other-column",
        "quoted-approval-after-block",
        "two-verdict-lines",
    ],
)
def test_rn606_review_check_fails_closed(tmp_path: Path, text: str) -> None:
    _report(tmp_path, text)
    result = _check(tmp_path)
    assert result.exit_code == 1


def test_rn706_git_diff_refuses_repo_without_merge_base(tmp_path: Path) -> None:
    import pytest
    from trama.revisar import ReviewInputError, git_diff

    root = tmp_path / "scaffold"
    app = root / "app"
    app.mkdir(parents=True)
    _git(app, "init", "-q", "-b", "t-001-1-feature")
    (app / "x.py").write_text("x = 1\n")
    _git(app, "add", ".")
    _git(app, "commit", "-q", "-m", "feature")
    with pytest.raises(ReviewInputError, match="No merge base"):
        git_diff(root, "t-001-1-feature")


def test_rn706_git_diff_falls_back_to_scaffold_app_folder(tmp_path: Path) -> None:
    from trama.revisar import git_diff, review_repo

    root = tmp_path / "scaffold"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    (root / "README.md").write_text("scaffold\n")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "scaffold")
    _git(root, "switch", "-q", "-c", "t-001-1-feature")
    (root / "app").mkdir()
    (root / "app" / "x.py").write_text("x = 1\n")
    (root / "notes.md").write_text("outside app\n")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "feature")
    assert review_repo(root) == root
    diff = git_diff(root, "t-001-1-feature")
    assert "app/x.py" in diff
    assert "notes.md" not in diff


def test_rn706_empty_diff_says_to_commit(tmp_path: Path) -> None:
    import pytest
    from trama.revisar import ReviewInputError, git_diff

    root = _scaffold_with_app(tmp_path, "", "")
    (root / "app" / "draft.py").write_text("x = 1\n")
    with pytest.raises(ReviewInputError, match="Commit the changes"):
        git_diff(root, "t-001-1-feature")


# --- RN-606/RN-607: the security review is a required layer ----------------


def _row(item: int, result: str, note: str = "") -> str:
    return f"| {item} | Item {item} | {result} | {note} |"


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        (
            APPROVED.replace(", trama-agent:security-reviewer", ""),
            "security-reviewer",
        ),
        (
            APPROVED.replace(
                "Reviewers: trama-agent:architecture-reviewer, "
                "trama-agent:security-reviewer\n",
                "",
            ),
            "Reviewers",
        ),
        (APPROVED.replace(SECURITY, ""), "security section"),
        (
            APPROVED.replace("| 10 | Outside content treated as data | pass | |\n", ""),
            "missing item(s) 10",
        ),
        (
            APPROVED.replace(
                "| 10 | Outside content treated as data | pass | |",
                "| 10 | Outside content treated as data | pass | |\n"
                "| 10 | Outside content treated as data | pass | |",
            ),
            "more than once",
        ),
        (
            APPROVED.replace(
                "| n/a | The task adds no token or permission |", "| n/a | |"
            ),
            "reason",
        ),
        (
            APPROVED.replace(
                "| 3 | No query or command built from user text | pass |",
                "| 3 | No query or command built from user text | fail |",
            ),
            "item 3",
        ),
        (
            APPROVED.replace(
                "| 3 | No query or command built from user text | pass |",
                "| 3 | No query or command built from user text | fix |",
            ),
            "item 8",
        ),
        (
            APPROVED.replace(
                "| 6 | Errors without internal detail | pass |",
                "| 6 | Errors without internal detail | looks fine |",
            ),
            "item 6",
        ),
    ],
    ids=[
        "security-reviewer-not-listed",
        "no-reviewers-line",
        "no-security-section",
        "item-missing",
        "item-repeated",
        "not-applicable-without-reason",
        "failed-item",
        "fix-outside-item-8",
        "unknown-result",
    ],
)
def test_rn606_review_check_requires_security_layer(
    tmp_path: Path, text: str, reason: str
) -> None:
    _report(tmp_path, text)
    result = _check(tmp_path)
    assert result.exit_code == 1, result.output
    assert reason in result.output


def test_rn607_item_8_low_vulnerability_is_fix_and_passes(tmp_path: Path) -> None:
    text = APPROVED.replace(
        "| 8 | New dependency justified and audited | n/a | No new dependency |",
        "| 8 | New dependency justified and audited | fix | One medium CVE, FIX row |",
    )
    _report(tmp_path, text)
    result = _check(tmp_path)
    assert result.exit_code == 0, result.output


def test_rn606_security_section_in_portuguese(tmp_path: Path) -> None:
    rows = "\n".join(
        _row(i, "não se aplica", "fora do escopo") if i == 7 else _row(i, "ok")
        for i in range(1, 11)
    )
    text = (
        "# Revisão de T-001-1\n\n"
        "Revisores: trama-agent:architecture-reviewer, trama-agent:security-reviewer\n\n"
        "## Segurança\n\n"
        "| # | Item | Resultado | Nota |\n| --- | --- | --- | --- |\n"
        f"{rows}\n\n"
        "VERDICT: approved for PR\n"
    )
    _report(tmp_path, text)
    result = _check(tmp_path)
    assert result.exit_code == 0, result.output


def test_rn606_security_rows_outside_the_section_do_not_count(tmp_path: Path) -> None:
    moved = (
        APPROVED.replace(SECURITY, "")
        + "\n"
        + SECURITY.replace("## Security", "## Notes")
    )
    _report(tmp_path, moved)
    result = _check(tmp_path)
    assert result.exit_code == 1
    assert "security heading" in result.output


FENCE = "```"
FAILED_3 = SECURITY.replace(
    "| 3 | No query or command built from user text | pass |",
    "| 3 | No query or command built from user text | fail |",
)


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        (
            # An all-pass table in a fence must not hide the real, failing one.
            APPROVED.replace(
                SECURITY, f"{FENCE}markdown\n{SECURITY}{FENCE}\n\n{FAILED_3}"
            ),
            "item 3",
        ),
        (
            # A second security section with the failing table.
            APPROVED.replace(SECURITY, SECURITY + "\n" + FAILED_3),
            "more than one security table",
        ),
        (
            # A failing row hidden under another heading.
            APPROVED.replace(
                "VERDICT:",
                "## Notes\n\n| 3 | No query | fail | |\n\nVERDICT:",
            ),
            "outside the security table",
        ),
        (
            APPROVED.replace(
                "trama-agent:security-reviewer",
                "(trama-agent:security-reviewer did not run)",
            ),
            "does not list",
        ),
        (
            APPROVED.replace(
                "trama-agent:security-reviewer", "no-trama-agent:security-reviewer"
            ),
            "does not list",
        ),
        (
            APPROVED.replace("trama-agent:security-reviewer", "security-reviewer"),
            "does not list",
        ),
        (
            APPROVED.replace(", trama-agent:security-reviewer", "")
            + f"\n{FENCE}\nReviewers: trama-agent:security-reviewer\n{FENCE}\n",
            "does not list",
        ),
        (
            APPROVED + "\nRevisores: trama-agent:security-reviewer\n",
            "2 'Reviewers:' lines",
        ),
        (
            SECURITY.join(APPROVED.split(SECURITY)).replace(
                "| 3 | No query or command built from user text | pass | |",
                "| 3 | No query or command built from user text | pass | |\n"
                "| 3. | No query | fail | |",
            ),
            "more than once",
        ),
        (
            APPROVED.replace("| 3 | No query", "| ³ | No query"),
            "without an item number",
        ),
        (
            APPROVED.replace(
                "| 3 | No query or command built from user text | pass | |",
                "| 3 | No query or command built from user text | pass | | fail |",
            ),
            "cells",
        ),
        (
            APPROVED.replace(
                "| n/a | The task adds no token or permission |", "| n/a | - |"
            ),
            "without a reason",
        ),
        (
            APPROVED.replace(
                "| 8 | New dependency justified and audited | n/a | No new dependency |",
                "| 8 | New dependency justified and audited | fix | |",
            ),
            "without a note",
        ),
    ],
    ids=[
        "fenced-pass-table-hides-failure",
        "second-security-section",
        "numbered-row-under-other-heading",
        "reviewer-named-as-not-run",
        "reviewer-name-with-prefix",
        "reviewer-without-plugin-prefix",
        "reviewers-line-only-in-fence",
        "two-reviewers-lines",
        "duplicate-item-with-dot",
        "superscript-digit",
        "extra-column",
        "reason-without-words",
        "fix-without-note",
    ],
)
def test_rn606_security_layer_cannot_be_faked(
    tmp_path: Path, text: str, reason: str
) -> None:
    _report(tmp_path, text)
    result = _check(tmp_path)
    assert result.exit_code == 1, result.output
    assert reason in result.output
    assert "Traceback" not in result.output


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (
            "| 1 | Input validated at the edge | pass |",
            "| 1 | Input validated at the edge | Passed |",
        ),
        (
            "| 1 | Input validated at the edge | pass |",
            "| 1 | Input validated at the edge | `pass` |",
        ),
        (
            "| 1 | Input validated at the edge | pass |",
            "| 1 | Input validated at the edge | **pass** |",
        ),
        (
            "| 1 | Input validated at the edge | pass |",
            "| 1 | Input validated at the edge | Pass ✅ |",
        ),
        (
            "| 7 | Least-privilege tokens and permissions | n/a |",
            "| 7 | Least-privilege tokens and permissions | Not applicable. |",
        ),
        ("| 1 |", "| **1** |"),
        (
            "| 1 | Input validated at the edge | pass |",
            "| 1 | Input validated at the edge | _pass_ |",
        ),
        ("## Security\n", "## Security\n\n### Checklist\n"),
        (
            "## Security\n",
            "## Security findings\n\nNone beyond the table above.\n\n## Security checklist\n",
        ),
    ],
    ids=[
        "passed",
        "backticks",
        "bold",
        "emoji",
        "not-applicable",
        "bold-number",
        "underscores",
        "table-in-subsection",
        "two-security-headings",
    ],
)
def test_rn606_security_layer_accepts_plausible_wording(
    tmp_path: Path, old: str, new: str
) -> None:
    assert old in APPROVED
    _report(tmp_path, APPROVED.replace(old, new))
    result = _check(tmp_path)
    assert result.exit_code == 0, result.output


ROW_3 = "| 3 | No query or command built from user text | pass | |"


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        (APPROVED.replace(ROW_3, ROW_3 + "\n3 | No query | fail | SQL"), "outside"),
        (
            APPROVED.replace("VERDICT:", "> | 3 | No query | fail | SQL |\n\nVERDICT:"),
            "outside",
        ),
        (APPROVED.replace("VERDICT:", "<!-- hidden -->\n\nVERDICT:"), "HTML"),
        (
            APPROVED.replace(
                "VERDICT:", "<table><tr><td>3</td></tr></table>\n\nVERDICT:"
            ),
            "HTML",
        ),
        (
            APPROVED.replace(
                SECURITY,
                "## Security\n\n"
                + "\n".join("    " + line for line in SECURITY.splitlines()[2:])
                + "\n",
            ),
            "indented as code",
        ),
        (
            APPROVED.replace("VERDICT:", f"{FENCE}\nnever closed\n\nVERDICT:"),
            "never closed",
        ),
        (
            # Inside a four-backtick fence, a three-backtick line does not close it.
            APPROVED.replace(
                SECURITY, f"## Security\n\n````md\n{FENCE}\n{SECURITY}````\n"
            ),
            "no security section",
        ),
        (
            # A fence line with an info string does not close a fence.
            APPROVED.replace(
                SECURITY,
                f"## Security\n\n{FENCE}text\nx\n{FENCE}text\n{SECURITY}{FENCE}\n",
            ),
            "no security section",
        ),
        (
            APPROVED.replace(
                "| # | Item | Result | Note |", "| # | Item | Result | Result | Note |"
            ),
            "exactly the columns",
        ),
        (
            APPROVED.replace(
                "| # | Item | Result | Note |", "| # | Item | Result | Status |"
            ),
            "exactly the columns",
        ),
        (APPROVED.replace(ROW_3, ROW_3.replace("| pass |", "| ❌ pass |")), "item 3"),
    ],
    ids=[
        "row-without-leading-pipe",
        "row-in-blockquote",
        "html-comment",
        "html-table",
        "table-indented-as-code",
        "unclosed-fence",
        "longer-fence-not-closed-by-shorter",
        "fence-with-info-does-not-close",
        "duplicate-result-column",
        "unknown-column",
        "cross-mark-before-pass",
    ],
)
def test_rn606_security_layer_reads_markdown_as_rendered(
    tmp_path: Path, text: str, reason: str
) -> None:
    _report(tmp_path, text)
    result = _check(tmp_path)
    assert result.exit_code == 1, result.output
    assert reason in result.output
    assert "Traceback" not in result.output


def test_rn706_review_check_refuses_report_that_is_not_utf8(tmp_path: Path) -> None:
    path = tmp_path / "docs" / "reviews" / "T-001-1.md"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"\xff\xfe VERDICT: approved for PR")
    result = _check(tmp_path)
    assert result.exit_code == 1
    assert "UTF-8" in result.output
    assert "Traceback" not in result.output
