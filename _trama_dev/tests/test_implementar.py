"""T-22: implement tests."""

from __future__ import annotations

from pathlib import Path

from trama.contracts.plan import Plan, Task
from trama.implementar import implement_task, show_task_status


def make_plan(tmp_path: Path) -> Plan:
    return Plan(
        id="001",
        title="plano",
        spec_sha256="a" * 64,
        rn=["RN-001"],
        tasks=[
            Task(
                id="T-001-1",
                title="criar modelo",
                layer="model",
                files=["app/models/user.py", "tests/models/test_user.py"],
                acceptance=["user is saved"],
                tests=["test_user"],
            )
        ],
        risks=[],
    )


def test_implement_task_creates_files(tmp_path):
    plan = make_plan(tmp_path)
    task = plan.tasks[0]
    created = implement_task(task, tmp_path)
    assert any("app/models/user.py" in p.as_posix() for p in created)
    assert any("tests/models/test_user.py" in p.as_posix() for p in created)


def test_implement_task_idempotent(tmp_path):
    plan = make_plan(tmp_path)
    task = plan.tasks[0]
    implement_task(task, tmp_path)
    created = implement_task(task, tmp_path)
    assert created == []


def test_show_task_status_found(tmp_path):
    plan = make_plan(tmp_path)
    status = show_task_status("T-001-1", plan)
    assert status["found"] is True
    assert status["id"] == "T-001-1"
    assert status["title"] == "criar modelo"
    assert status["layer"] == "model"
    assert "app/models/user.py" in status["files"]


def test_show_task_status_not_found(tmp_path):
    plan = make_plan(tmp_path)
    status = show_task_status("T-999-9", plan)
    assert status["found"] is False
    assert "not found" in status["error"]
