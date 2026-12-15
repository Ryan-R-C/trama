"""T-23: tests for revisar module."""

from __future__ import annotations

from pathlib import Path

from trama.revisar import review_diff, task_id_from_branch


def test_task_id_from_branch() -> None:
    assert task_id_from_branch("t-003-2-limite-coluna") == "T-003-2"
    assert task_id_from_branch("t-001-1-nome") == "T-001-1"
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
    achados = review_diff(diff)
    bloqueios = [a for a in achados if a["nivel"] == "bloqueia"]
    assert len(bloqueios) >= 1
    assert "SQL" in bloqueios[0]["descricao"]


def test_review_diff_blocks_secret_log(tmp_path: Path) -> None:
    diff = """diff --git a/app/controllers/auth_controller.py b/app/controllers/auth_controller.py
index 1234567..abcdefg 100644
--- a/app/controllers/auth_controller.py
+++ b/app/controllers/auth_controller.py
@@ -1,3 +1,4 @@
+print(f"Senha do usuario: {senha}")
"""
    achados = review_diff(diff)
    bloqueios = [a for a in achados if a["nivel"] == "bloqueia"]
    assert len(bloqueios) >= 1
    assert "segredo" in bloqueios[0]["descricao"].lower()


def test_review_diff_flags_fastapi_in_service(tmp_path: Path) -> None:
    diff = """diff --git a/app/services/order_service.py b/app/services/order_service.py
index 1234567..abcdefg 100644
--- a/app/services/order_service.py
+++ b/app/services/order_service.py
@@ -1,3 +1,4 @@
+from fastapi import HTTPException
"""
    achados = review_diff(diff)
    corrigir = [a for a in achados if a["nivel"] == "corrigir"]
    assert len(corrigir) >= 1
    assert "MVC" in corrigir[0]["descricao"]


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
    achados = review_diff(diff)
    assert len(achados) == 0
