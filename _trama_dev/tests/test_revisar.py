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
