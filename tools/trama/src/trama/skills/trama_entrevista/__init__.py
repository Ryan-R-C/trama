"""Skill trama-entrevista: Extract structured spec (Spec) from a Markdown briefing."""

import re
from pathlib import Path

from trama.contracts.spec import BusinessRule, Spec


def extract_spec_from_briefing(
    briefing_path: Path, project_name: str = "MyApplication"
) -> Spec:
    """Read a Markdown briefing file and extract ID, briefing, objectives, and business rules."""
    content = briefing_path.read_text(encoding="utf-8")

    # Extract title or use default
    title_match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
    title_match.group(1).strip() if title_match else project_name

    # Extract objectives (sections with 'Objectives' or 'Goals')
    objectives = []
    for match in re.finditer(
        r"##\s+Objectives?\n(.*?)(?=\n##|\Z)", content, re.DOTALL | re.IGNORECASE
    ):
        lines = match.group(1).strip().split("\n")
        for line in lines:
            cleaned = re.sub(r"^[-*]\s*", "", line).strip()
            if cleaned:
                objectives.append(cleaned)

    if not objectives:
        objectives = ["Develop the application according to the briefing."]

    # Extract business rules (pattern RN-001 or similar)
    rules = []
    rn_matches = re.finditer(r"(RN-\d{1,3}):\s*(.*)", content)
    for m in rn_matches:
        rn_id = m.group(1)
        descricao = m.group(2).strip()
        rules.append(
            BusinessRule(
                id=rn_id,
                rule=descricao,
                example=f"Example of {rn_id}",
                expected_test=f"test_{rn_id.lower()}",
                source="briefing",
            )
        )

    if not rules:
        rules.append(
            BusinessRule(
                id="RN-01",
                rule="The application must work correctly.",
                example="User accesses the home page",
                expected_test="test_rn01_basic",
                source="generated",
            )
        )

    return Spec(
        version=1,
        briefing=content[:500],  # First 500 chars as briefing summary
        objectives=objectives,
        rules=rules,
    )
