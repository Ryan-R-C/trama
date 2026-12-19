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

APPROVED = """# Review of T-001-1

| Level | File | Line | Finding | Action |
| --- | --- | --- | --- | --- |
| SUGGESTION | app/views/card.py | 7 | Constrain title in schema | Add max_length |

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
