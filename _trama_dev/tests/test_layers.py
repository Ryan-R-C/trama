"""Layer tests."""

from __future__ import annotations

from trama.contracts.spec import BusinessRule, Spec


def test_spec_layer_fields():
    spec = Spec(
        version=1,
        briefing="brief",
        objectives=["objective"],
        rules=[
            BusinessRule(
                id="RN-001",
                rule="rule one",
                example="example one",
                expected_test="test_rule_one",
                source="briefing",
            )
        ],
    )
    assert spec.rules[0].rule == "rule one"
    assert spec.rules[0].example == "example one"
    assert spec.rules[0].expected_test == "test_rule_one"
    assert spec.rules[0].source == "briefing"
