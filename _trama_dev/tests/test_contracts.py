"""T-06: contract (Pydantic) tests — spec, plan, board, approval."""

from __future__ import annotations

import pytest
from trama.contracts.approval import Approval
from trama.contracts.board import Board
from trama.contracts.plan import Plan, Task
from trama.contracts.spec import BusinessRule, Spec


def test_spec_obrigatorios():
    spec = Spec(
        version=1,
        briefing="criar uma app",
        objectives=["criar app"],
    )
    assert spec.version == 1
    assert spec.objectives == ["criar app"]


def test_spec_rules():
    spec = Spec(
        version=1,
        briefing="brief",
        objectives=["obj"],
        rules=[
            BusinessRule(
                id="RN-001",
                rule="regra",
                example="exemplo",
                expected_test="test_rn001",
                source="briefing",
            )
        ],
    )
    assert len(spec.rules) == 1
    assert spec.rules[0].rule == "regra"


def test_plan_task():
    task = Task(
        id="T-001-1",
        title="tarefa",
        layer="model",
        files=["app/models/user.py"],
        acceptance=["aceite"],
        tests=["test_user"],
    )
    assert task.layer == "model"
    assert task.files == ["app/models/user.py"]


def test_plan_full():
    plan = Plan(
        id="001",
        title="plano",
        spec_sha256="a" * 64,
        rn=["RN-001"],
        tasks=[
            Task(
                id="T-001-1",
                title="tarefa",
                layer="service",
                files=["app/services/x.py"],
                acceptance=[],
                tests=[],
            )
        ],
        risks=[],
    )
    assert plan.tasks[0].layer == "service"


def test_board_valid():
    board = Board(
        version=1,
        columns=["Ideas", "Spec", "Plan", "Approved", "In Progress", "Review", "Done"],
        cards=[
            {
                "id": "T-001-1",
                "title": "card",
                "column": "Ideas",
                "plan": "docs/plans/001-plano.md",
                "updated_at": "2024-01-01T00:00:00Z",
            }
        ],
    )
    assert len(board.cards) == 1
    assert board.cards[0].column == "Ideas"


def test_board_missing_columns():
    with pytest.raises(ValueError, match="columns must contain at least"):
        Board(
            version=1,
            columns=["Ideas"],
            cards=[
                {
                    "id": "T-001-1",
                    "title": "card",
                    "column": "Ideas",
                    "plan": "docs/plans/001-plano.md",
                    "updated_at": "2024-01-01T00:00:00Z",
                }
            ],
        )


def test_approval_valid():
    approval = Approval(
        version=1,
        type="plan",
        document="docs/plans/001-plano.md",
        sha256="a" * 64,
        approved_by="dev <dev@email.com>",
        at="2024-01-01T00:00:00Z",
        origin="local",
    )
    assert approval.type == "plan"
    assert approval.sha256 == "a" * 64


def test_approval_with_scope():
    approval = Approval(
        version=1,
        type="plan",
        document="docs/plans/001-plano.md",
        sha256="a" * 64,
        approved_by="dev <dev@email.com>",
        at="2024-01-01T00:00:00Z",
        origin="local",
        task="T-001-1",
        scope_tasks=[
            {
                "id": "T-001-1",
                "files": ["app/models/user.py"],
            }
        ],
    )
    assert approval.task == "T-001-1"
    assert len(approval.scope_tasks) == 1
    assert approval.scope_tasks[0].files == ["app/models/user.py"]


def test_invalid_sha256():
    with pytest.raises(ValueError, match="must be exactly 64 hexadecimal"):
        Approval(
            version=1,
            type="plan",
            document="docs/plans/001-plano.md",
            sha256="too-short",
            approved_by="dev",
            at="2024-01-01T00:00:00Z",
            origin="local",
        )


def test_invalid_type():
    with pytest.raises(ValueError, match="type must be one of"):
        Approval(
            version=1,
            type="invalid",
            document="docs/plans/001-plano.md",
            sha256="a" * 64,
            approved_by="dev",
            at="2024-01-01T00:00:00Z",
            origin="local",
        )


def test_invalid_layer():
    with pytest.raises(ValueError, match="layer must be one of"):
        Task(
            id="T-001-1",
            title="tarefa",
            layer="invalid",
            files=["x.py"],
            acceptance=[],
            tests=[],
        )


def test_invalid_rn_id():
    with pytest.raises(ValueError, match="must follow pattern RN-XXX"):
        BusinessRule(
            id="invalid",
            rule="regra",
            example="exemplo",
            expected_test="test",
            source="briefing",
        )


def test_model_dump_has_no_ports_undefined():
    spec = Spec(
        version=1,
        briefing="brief",
        objectives=["obj"],
    )
    dumped = spec.model_dump()
    assert "ports" not in dumped
