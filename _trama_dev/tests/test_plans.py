"""T-11: plan tests."""

from __future__ import annotations

from trama.contracts.spec import BusinessRule, Spec
from trama.plans import create_plan


def make_spec() -> Spec:
    return Spec(
        version=1,
        briefing="briefing",
        objectives=["criar app"],
        rules=[
            BusinessRule(
                id="RN-001",
                rule="regra 1",
                example="exemplo 1",
                expected_test="test_rn001",
                source="briefing",
            ),
            BusinessRule(
                id="RN-002",
                rule="regra 2",
                example="exemplo 2",
                expected_test="test_rn002",
                source="briefing",
            ),
        ],
    )


def test_create_plan_from_spec(tmp_path):
    spec = make_spec()
    plans_dir = tmp_path / "docs" / "plans"
    plan = create_plan(spec, plans_dir, title="Plano Teste")
    assert len(plan.tasks) == 2
    assert plan.tasks[0].id == "T-001-1"
    assert plan.tasks[0].layer == "model"
    assert len(plan.tasks[0].files) <= 5
    assert plan.tasks[0].files == [
        "app/models/regra-1.py",
        "tests/models/test_regra-1.py",
    ]


def test_plan_render_markdown(tmp_path):
    from trama.plans import render_plan_markdown

    spec = make_spec()
    plans_dir = tmp_path / "docs" / "plans"
    plan = create_plan(spec, plans_dir, title="Plano de Teste")
    md = render_plan_markdown(plan)
    assert "---\n" in md
    assert "Plano de Teste" in md
    assert "tasks:" in md


def test_plan_files_per_layer(tmp_path):
    from trama.plans import create_plan

    spec = Spec(
        version=1,
        briefing="brief",
        objectives=["obj"],
        rules=[
            BusinessRule(
                id="RN-001",
                rule="model rule",
                example="example",
                expected_test="test_model",
                source="briefing",
            ),
        ],
    )
    plans_dir = tmp_path / "docs" / "plans"
    plan = create_plan(spec, plans_dir, title="Plano")
    assert plan.tasks[0].layer == "model"
    assert plan.tasks[0].files[0].endswith(".py")
