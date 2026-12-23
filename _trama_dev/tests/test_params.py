"""Spec section 13: parameters come from .trama/config.toml with defaults."""

from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner
from trama.cli import main
from trama.contracts.spec import BusinessRule, Spec
from trama.params import DEFAULTS, ParamsError, load_params
from trama.plans import create_plan

SECTION_13 = {
    "MAX_QUESTIONS_PER_BLOCK": 4,
    "MAX_FILES_PER_TASK": 5,
    "HOOK_TIMEOUT_MS": 200,
    "MAX_STOP_RETRIES": 3,
    "STOP_OUTPUT_LINES": 40,
    "CI_WARN_DAYS": 7,
    "MAX_TURNS_PLAN": 40,
    "MAX_TURNS_IMPLEMENT": 60,
    "JOB_TIMEOUT_MIN": 45,
    "DOCS_LANGUAGE": "pt-BR",
    "PILOT_GREEN_TARGET": 0.70,
    "BENCHMARK_RUNS": 3,
}


def write_config(root: Path, text: str) -> Path:
    config = root / ".trama" / "config.toml"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(text, encoding="utf-8")
    return config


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
        ],
    )


def test_params_section13_defaults_match_table():
    assert DEFAULTS == SECTION_13
    assert isinstance(DEFAULTS["PILOT_GREEN_TARGET"], float)


def test_rn402_max_files_per_task_defaults_to_5(tmp_path):
    assert load_params(tmp_path)["MAX_FILES_PER_TASK"] == 5


def test_params_section13_missing_params_section_uses_defaults(tmp_path):
    write_config(tmp_path, '[project]\nname = "x"\n')
    assert load_params(tmp_path) == SECTION_13


def test_params_section13_config_overrides_default(tmp_path):
    write_config(
        tmp_path,
        '[params]\nMAX_FILES_PER_TASK = 3\nDOCS_LANGUAGE = "en"\n'
        "PILOT_GREEN_TARGET = 1\n",
    )
    params = load_params(tmp_path)
    assert params["MAX_FILES_PER_TASK"] == 3
    assert params["DOCS_LANGUAGE"] == "en"
    assert params["PILOT_GREEN_TARGET"] == 1.0
    assert isinstance(params["PILOT_GREEN_TARGET"], float)
    assert params["HOOK_TIMEOUT_MS"] == 200


def test_params_section13_unknown_key_rejected(tmp_path):
    config = write_config(tmp_path, "[params]\nMAX_FILES = 3\n")
    with pytest.raises(ParamsError) as error:
        load_params(tmp_path)
    assert str(config) in str(error.value)
    assert "MAX_FILES" in str(error.value)


@pytest.mark.parametrize(
    "line",
    [
        'MAX_FILES_PER_TASK = "3"',
        "MAX_FILES_PER_TASK = 3.0",
        "MAX_FILES_PER_TASK = true",
        "DOCS_LANGUAGE = 1",
        "PILOT_GREEN_TARGET = true",
        'PILOT_GREEN_TARGET = "0.8"',
    ],
)
def test_params_section13_wrong_type_rejected(tmp_path, line):
    config = write_config(tmp_path, f"[params]\n{line}\n")
    key = line.split(" ")[0]
    with pytest.raises(ParamsError) as error:
        load_params(tmp_path)
    assert str(config) in str(error.value)
    assert key in str(error.value)


def test_params_section13_params_not_a_table_rejected(tmp_path):
    config = write_config(tmp_path, "params = 3\n")
    with pytest.raises(ParamsError) as error:
        load_params(tmp_path)
    assert str(config) in str(error.value)
    assert "params" in str(error.value)


def test_params_section13_unreadable_config_fails_closed(tmp_path):
    config = write_config(tmp_path, "[params\nMAX_FILES_PER_TASK = 3\n")
    with pytest.raises(ParamsError) as error:
        load_params(tmp_path)
    assert str(config) in str(error.value)


def test_rn402_create_plan_honors_lower_max_files_per_task(tmp_path):
    plan = create_plan(make_spec(), tmp_path / "plans", max_files_per_task=1)
    assert plan.tasks[0].files == ["app/models/regra-1.py"]


def test_rn402_plan_new_reads_max_files_per_task_from_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    write_config(Path.cwd(), "[params]\nMAX_FILES_PER_TASK = 1\n")
    Path("spec.json").write_text(make_spec().model_dump_json(), encoding="utf-8")
    result = runner.invoke(main, ["plan", "new", "--spec", "spec.json"])
    assert result.exit_code == 0, result.output
    plan_file = next(Path("docs/plans").glob("*.md"))
    text = plan_file.read_text(encoding="utf-8")
    assert "app/models/regra-1.py" in text
    assert "tests/models/test_regra-1.py" not in text


def test_params_section13_plan_new_fails_closed_on_bad_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    write_config(Path.cwd(), "[params]\nMAX_FILES = 1\n")
    Path("spec.json").write_text(make_spec().model_dump_json(), encoding="utf-8")
    result = runner.invoke(main, ["plan", "new", "--spec", "spec.json"])
    assert result.exit_code == 1
    assert "❌" in result.stderr
    assert "MAX_FILES" in result.stderr
    assert not Path("docs/plans").exists()
