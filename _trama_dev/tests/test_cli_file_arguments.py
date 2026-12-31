"""CLI file arguments refuse a folder with a usage error, not a traceback."""

from pathlib import Path

import click
import pytest
from click.testing import CliRunner
from trama.cli import main

# Path parameters that name a folder, not a file.
FOLDER_PARAMETERS = {"plans_dir", "root_path", "root", "project_path", "repo_path"}

DIR = "docs/spec"

CASES = [
    ["validate", "plan", DIR],
    ["plan", "new", "--spec", DIR],
    ["approve", "spec", DIR],
    ["board", "init", "--path", DIR],
    ["board", "show", "--path", DIR],
    ["board", "move", "--path", DIR, "X", "PLAN"],
    ["board", "add", "--path", DIR, "--plan", DIR, "--title", "x"],
    ["task", "show", "--plan", DIR, "T-001-1"],
    ["task", "list", "--plan", DIR],
    ["implement", "status", "--plan", DIR],
]


@pytest.mark.parametrize("args", CASES, ids=lambda a: " ".join(a[:2]))
def test_file_argument_refuses_a_folder_without_traceback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, args: list[str]
) -> None:
    (tmp_path / DIR).mkdir(parents=True)
    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(main, args)

    assert result.exit_code == 2, result.output
    assert isinstance(result.exception, SystemExit), result.exception
    assert "is a directory" in result.output


def _path_parameters(
    command: click.Command, prefix: str = ""
) -> list[tuple[str, click.Parameter]]:
    found = [
        (f"{prefix}{command.name}", p)
        for p in command.params
        if isinstance(p.type, click.Path)
    ]
    if isinstance(command, click.Group):
        for sub in command.commands.values():
            found += _path_parameters(sub, f"{prefix}{command.name} ")
    return found


def test_every_file_path_parameter_refuses_a_folder() -> None:
    parameters = _path_parameters(main)
    assert parameters
    for where, parameter in parameters:
        assert isinstance(parameter.type, click.Path)
        if parameter.name in FOLDER_PARAMETERS:
            continue
        assert not parameter.type.dir_okay, f"{where} {parameter.name}"
