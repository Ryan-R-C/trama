"""T-23: tests for revisar module."""

from __future__ import annotations

from pathlib import Path

from trama.revisar import review_diff, task_id_from_branch


def test_task_id_from_branch() -> None:
    assert task_id_from_branch("t-003-2-column-limit") == "T-003-2"
    assert task_id_from_branch("t-001-1-name") == "T-001-1"
    assert task_id_from_branch("main") is None
    assert task_id_from_branch("feature-x") is None


def test_review_diff_blocks_sql_concatenation(tmp_path: Path) -> None:
    diff = """diff --git a/app/services/user_service.py b/app/services/user_service.py
index 1234567..abcdefg 100644
--- a/app/services/user_service.py
+++ b/app/services/user_service.py
@@ -1,3 +1,4 @@
+def get_user(name):
+    return execute("SELECT * FROM users WHERE name = '" + name + "'")
"""
    findings = review_diff(diff)
    blocks = [f for f in findings if f["level"] == "block"]
    assert len(blocks) >= 1
    assert "SQL" in blocks[0]["description"]


def test_review_diff_blocks_secret_log(tmp_path: Path) -> None:
    diff = """diff --git a/app/controllers/auth_controller.py b/app/controllers/auth_controller.py
index 1234567..abcdefg 100644
--- a/app/controllers/auth_controller.py
+++ b/app/controllers/auth_controller.py
@@ -1,3 +1,4 @@
+print(f"User password: {password}")
"""
    findings = review_diff(diff)
    blocks = [f for f in findings if f["level"] == "block"]
    assert len(blocks) >= 1
    assert "secret" in blocks[0]["description"].lower()


def test_review_diff_flags_fastapi_in_service(tmp_path: Path) -> None:
    diff = """diff --git a/app/services/order_service.py b/app/services/order_service.py
index 1234567..abcdefg 100644
--- a/app/services/order_service.py
+++ b/app/services/order_service.py
@@ -1,3 +1,4 @@
+from fastapi import HTTPException
"""
    findings = review_diff(diff)
    fixes = [f for f in findings if f["level"] == "fix"]
    assert len(fixes) >= 1
    assert "MVC" in fixes[0]["description"]


def test_review_diff_clean_code(tmp_path: Path) -> None:
    diff = """diff --git a/app/models/user.py b/app/models/user.py
index 1234567..abcdefg 100644
--- a/app/models/user.py
+++ b/app/models/user.py
@@ -1,3 +1,4 @@
+class User:
+    name: str
+    email: str
"""
    findings = review_diff(diff)
    assert len(findings) == 0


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


def test_rn706_review_reads_app_git_and_blocks(tmp_path: Path) -> None:
    from trama.revisar import review_task

    root = _scaffold_with_app(
        tmp_path,
        "services/user_service.py",
        "def get(name):\n"
        '    return execute("SELECT * FROM users WHERE name = \'" + name + "\'")\n',
    )
    report = review_task("T-001-1", root)
    assert "Verdict: blocked" in report.read_text()
    assert report.parent == root / "docs" / "reviews"


def test_rn706_review_refuses_empty_diff(tmp_path: Path) -> None:
    import pytest
    from trama.revisar import review_task

    root = _scaffold_with_app(tmp_path, "", "")
    with pytest.raises(SystemExit) as exc:
        review_task("T-001-1", root)
    assert exc.value.code == 1
    assert not (root / "docs" / "reviews").exists()


def test_rn706_review_refuses_branch_of_other_task(tmp_path: Path) -> None:
    import pytest
    from trama.revisar import review_task

    root = _scaffold_with_app(tmp_path, "x.py", "x = 1\n")
    with pytest.raises(SystemExit) as exc:
        review_task("T-002-1", root)
    assert exc.value.code == 1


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
