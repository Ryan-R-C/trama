"""Layout of the Claude Code plugin (T-46, RN-909)."""

import json
import re
import tomllib
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
PLUGIN_DIR = ROOT / ".claude-plugin"
SKILLS_DIR = ROOT / "skills"
PACKAGE_SKILLS = ROOT / "tools" / "trama" / "src" / "trama" / "skills"

PLUGIN_NAME = "trama-agent"
MARKETPLACE_NAME = "trama"
SKILL_SIZE_LIMIT = 20_000
DESCRIPTION_LIMIT = 1_024
EXPECTED_SKILLS = {
    "agent",
    "approve",
    "architecture",
    "board",
    "explain",
    "implement",
    "interview",
    "orchestrate",
    "plan",
    "review",
    "rules",
    "using-trama",
}
# approve is a human gate (RN-509); agent is the frozen Hermes skill, run
# only when the human names it, since only the entry skill and orchestrate
# invoke other skills (RN-910).
HUMAN_ONLY_SKILLS = {"agent", "approve"}
OLD_NAMES = (
    "entrevista",
    "regras",
    "arquitetura",
    "plano",
    "quadro",
    "aprovar",
    "implementar",
    "revisar",
    "orquestrador",
    "agente",
    "publicar",
    "teste-guiado",
    "explicar",
)


def _json(name: str) -> dict:
    return json.loads((PLUGIN_DIR / name).read_text(encoding="utf-8"))


def _frontmatter(skill_md: Path) -> dict:
    text = skill_md.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    assert match, f"{skill_md} has no YAML frontmatter"
    data = yaml.safe_load(match.group(1))
    assert isinstance(data, dict)
    return data


def _package_version_as_semver() -> str:
    pyproject = tomllib.loads((ROOT / "tools" / "trama" / "pyproject.toml").read_text())
    version: str = pyproject["project"]["version"]
    # PEP 440 "0.1.0.dev0" is SemVer "0.1.0-dev.0".
    return re.sub(r"\.dev(\d+)$", r"-dev.\1", version)


def _skill_dirs() -> list[Path]:
    return sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())


def test_rn909_plugin_manifest() -> None:
    plugin = _json("plugin.json")
    assert plugin["name"] == PLUGIN_NAME
    assert plugin["license"] == "MIT"
    assert plugin["description"]


def test_rn909_marketplace_lists_the_plugin_at_the_root() -> None:
    marketplace = _json("marketplace.json")
    assert marketplace["name"] == MARKETPLACE_NAME
    assert marketplace["owner"]["name"]
    [entry] = marketplace["plugins"]
    assert entry["name"] == PLUGIN_NAME
    assert entry["source"] == "./"


def test_rn909_versions_match_the_package() -> None:
    expected = _package_version_as_semver()
    assert _json("plugin.json")["version"] == expected
    assert _json("marketplace.json")["plugins"][0]["version"] == expected


def test_rn909_every_skill_is_in_the_plugin() -> None:
    assert {p.name for p in _skill_dirs()} == EXPECTED_SKILLS


def test_rn901_no_skill_left_in_the_package() -> None:
    assert not list(PACKAGE_SKILLS.glob("*/SKILL.md"))


@pytest.mark.parametrize("skill_dir", _skill_dirs(), ids=lambda p: p.name)
def test_rn909_skill_name_equals_folder(skill_dir: Path) -> None:
    assert _frontmatter(skill_dir / "SKILL.md")["name"] == skill_dir.name


@pytest.mark.parametrize("skill_dir", _skill_dirs(), ids=lambda p: p.name)
def test_rn903_skill_description_is_short(skill_dir: Path) -> None:
    description = _frontmatter(skill_dir / "SKILL.md")["description"]
    assert isinstance(description, str) and description.strip()
    assert len(description) < DESCRIPTION_LIMIT


@pytest.mark.parametrize("skill_dir", _skill_dirs(), ids=lambda p: p.name)
def test_rn909_skill_is_small(skill_dir: Path) -> None:
    assert (skill_dir / "SKILL.md").stat().st_size < SKILL_SIZE_LIMIT


@pytest.mark.parametrize("skill_dir", _skill_dirs(), ids=lambda p: p.name)
def test_rn909_skill_folder_holds_only_markdown(skill_dir: Path) -> None:
    stray = [p.name for p in skill_dir.rglob("*") if p.is_file() and p.suffix != ".md"]
    assert not stray, f"dev files in {skill_dir.name}: {stray}"


@pytest.mark.parametrize("skill_dir", _skill_dirs(), ids=lambda p: p.name)
def test_rn909_skills_call_each_other_by_plugin_name(skill_dir: Path) -> None:
    text = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
    old_commands = re.findall(r"/trama-(?:" + "|".join(OLD_NAMES) + r")\b", text)
    assert not old_commands, f"old slash commands in {skill_dir.name}: {old_commands}"


@pytest.mark.parametrize("name", sorted(HUMAN_ONLY_SKILLS))
def test_rn509_human_only_skill_is_not_model_invocable(name: str) -> None:
    assert (
        _frontmatter(SKILLS_DIR / name / "SKILL.md").get("disable-model-invocation")
        is True
    )
