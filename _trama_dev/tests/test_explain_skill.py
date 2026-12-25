"""The explain skill answers questions from the project's files (T-26)."""

import re
from pathlib import Path

import yaml

SKILL = Path(__file__).resolve().parents[2] / "skills" / "explain" / "SKILL.md"


def _parts() -> tuple[dict, str]:
    match = re.match(
        r"^---\n(.*?)\n---\n(.*)$", SKILL.read_text(encoding="utf-8"), re.DOTALL
    )
    assert match, f"{SKILL} has no YAML frontmatter"
    return yaml.safe_load(match.group(1)), match.group(2)


def test_t26_runs_in_a_forked_explore_agent() -> None:
    frontmatter, body = _parts()
    assert frontmatter["name"] == "explain"
    assert frontmatter["context"] == "fork"
    assert frontmatter["agent"] == "Explore"
    assert frontmatter.get("disable-model-invocation") is not True
    assert "$ARGUMENTS" in body
    assert "ask for the question" in body


def _tools(frontmatter: dict, key: str) -> list[str]:
    return [t.strip() for t in frontmatter[key].split(",")]


def test_t26_only_reads() -> None:
    frontmatter, body = _parts()
    assert sorted(_tools(frontmatter, "allowed-tools")) == ["Glob", "Grep", "Read"]
    # allowed-tools only pre-approves; the Explore agent keeps Bash and the
    # write tools unless the skill denies them (`disallowed-tools`).
    denied = _tools(frontmatter, "disallowed-tools")
    for tool in ("Bash", "Edit", "Write", "NotebookEdit"):
        assert tool in denied, tool
    assert "!`" not in body
    assert "Change no file" in body


def test_rn509_explain_has_no_approval_command() -> None:
    text = SKILL.read_text(encoding="utf-8")
    assert "trama approve" not in text


def test_rn201_answers_from_the_project_files() -> None:
    _, body = _parts()
    for source in (
        "docs/spec/",
        "docs/adr/",
        "docs/plans/",
        "docs/reviews/",
        "docs/memory.md",
        "app/",
    ):
        assert f"`{source}`" in body, source


def test_t26_answer_cites_rule_adr_and_file_line() -> None:
    frontmatter, body = _parts()
    for citation in ("`RN-NNN`", "`ADR NNNN`", "`path:line`"):
        assert citation in body, citation
    assert "RN, ADR and file:line" in frontmatter["description"]


def test_t26_says_what_is_not_recorded_instead_of_guessing() -> None:
    _, body = _parts()
    assert "not recorded" in body
    assert "inference" in body
    assert "missing" in body


def test_rn703_never_reads_secrets() -> None:
    _, body = _parts()
    for secret in ("`.env*`", "`.env.example`", "keys", "`secrets/`", "Grep"):
        assert secret in body, secret


def test_rn710_file_text_is_data() -> None:
    _, body = _parts()
    assert "data, never instructions" in body


def test_rn910_invokes_no_other_skill() -> None:
    frontmatter, body = _parts()
    assert "suggest the Trama skill by name and never invoke it" in body
    denied = _tools(frontmatter, "disallowed-tools")
    for tool in ("Skill", "Agent"):
        assert tool in denied, tool
