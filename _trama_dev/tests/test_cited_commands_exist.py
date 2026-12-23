"""Every ``trama`` command cited in the skills and docs exists in the Click CLI.

Skills call the CLI (RN-909, RN-912), so a citation with the wrong name or
shape only fails when an agent runs it. Commands are read from code (inline
spans, fenced blocks and ``Bash(...)`` patterns) and looked up in
``trama.cli.main`` by introspection; nothing is executed.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

import click
from trama.cli import main

ROOT = Path(__file__).resolve().parents[2]
SKILLS = sorted((ROOT / "skills").glob("*/SKILL.md"))
DOCS = [ROOT / "README.md", ROOT / "docs" / "commands.md"]

# Commands a text marks as planned but the CLI does not have yet, as
# "group subcommand": "T-NN" (the roadmap task that adds it). None today.
PLANNED: dict[str, str] = {}

_TRAMA = re.compile(r"(?<![\w/.-])trama(?=[ \t])")
_SPAN = re.compile(r"`([^`]+)`")
_BASH = re.compile(r"Bash\(([^)]*)\)")
_QUOTED = re.compile(r"\"[^\"]*\"|'[^']*'")
_END = re.compile(r"&&|;|\s\|\s|\s#")
# One word, or alternatives such as ``add|move``, ``add\|move`` or ``add/move``.
_WORD = re.compile(r"[a-z][a-z-]*(?:(?:\\?\||/)[a-z][a-z-]*)*")


def _code(text: str) -> Iterator[tuple[int, str]]:
    """Yield (line number, code) for each piece of code in a markdown file."""
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif fenced:
            yield number, re.sub(r"(^|\s)#.*", "", line)
        else:
            for pattern in (_SPAN, _BASH):
                for found in pattern.finditer(line):
                    yield number, found.group(1)


def _citations(text: str) -> Iterator[tuple[int, list[str]]]:
    """Yield (line number, tokens after ``trama``) for each cited command."""
    for number, code in _code(text):
        for found in _TRAMA.finditer(code):
            rest = _QUOTED.sub('""', code[found.end() :])
            tokens = _END.split(rest)[0].split()
            following = next(
                (i for i, token in enumerate(tokens) if token == "trama"), None
            )
            yield number, tokens[:following]


def _problems(tokens: list[str]) -> list[str]:
    """Compare one citation with the CLI; return what does not exist in it."""
    command: click.Command = main
    path = ["trama"]
    targets = [command]
    used = 0
    for token in tokens:
        word = token.rstrip("}]),.:")
        if not _WORD.fullmatch(word):
            break
        names = re.split(r"\\?\||/", word)
        if not isinstance(command, click.Group):
            # An argument: only a fixed set of choices can be checked.
            first = next(
                (p for p in command.params if isinstance(p, click.Argument)), None
            )
            choices = first and getattr(first.type, "choices", None)
            if first and choices and any(n not in choices for n in names):
                return [f"'{word}' is not a {first.name} of '{_join(path)}'"]
            break
        unknown = [n for n in names if n not in command.commands]
        if unknown:
            if _join([*path[1:], unknown[0]]) in PLANNED:
                return []
            return [f"'{unknown[0]}' is not a command of '{_join(path)}'"]
        used += 1
        targets = [command.commands[n] for n in names]
        path.append(word)
        if len(targets) > 1:
            break
        command = targets[0]

    problems = []
    # A quoted value or a skill argument right after a command that takes none.
    value = tokens[used] if used < len(tokens) else ""
    if (
        value.startswith(('""', "$"))
        and not isinstance(command, click.Group)
        and not any(isinstance(p, click.Argument) for p in command.params)
    ):
        problems.append(f"'{_join(path)}' takes no positional argument")

    cited = {t.split("=")[0].rstrip("}]),.:") for t in tokens[used:]}
    for option in sorted(c for c in cited if re.fullmatch(r"--[a-z][a-z-]*", c)):
        if option != "--help" and not all(
            option in {o for p in t.params for o in (*p.opts, *p.secondary_opts)}
            for t in targets
        ):
            problems.append(f"'{option}' is not an option of '{_join(path)}'")
    return problems


def _join(words: list[str]) -> str:
    return " ".join(words)


def _check(files: list[Path]) -> list[str]:
    failures = []
    for file in files:
        name = file.relative_to(ROOT).as_posix()
        for number, tokens in _citations(file.read_text(encoding="utf-8")):
            cited = _join(["trama", *tokens])
            failures += [f"{name}:{number}: {cited} — {p}" for p in _problems(tokens)]
    return list(dict.fromkeys(failures))


def test_skill_commands_exist_in_the_cli():
    """RN-909/RN-912: the skills call the CLI, so what they cite must exist."""
    found = sum(len(list(_citations(f.read_text(encoding="utf-8")))) for f in SKILLS)
    assert found >= 40, f"the extractor only found {found} commands in the skills"
    failures = _check(SKILLS)
    assert not failures, "\n" + "\n".join(failures)


def test_readme_and_command_map_commands_exist():
    for doc in DOCS:
        assert list(_citations(doc.read_text(encoding="utf-8"))), f"nothing in {doc}"
    failures = _check(DOCS)
    assert not failures, "\n" + "\n".join(failures)


def test_extractor_reads_commands_from_code_only():
    text = (
        "allowed-tools: Read Bash(uv run --project tools/trama trama review *)\n"
        "!`uv run --project tools/trama trama task show $0 --plan $1`\n"
        "The trama package and `trama-agent:plan` are not commands.\n"
        "```bash\n"
        "uv sync --project tools/trama    # Install trama package\n"
        'trama agent spawn --skill x "say --nothing" | grep trama\n'
        "```"
    )
    assert list(_citations(text)) == [
        (1, ["review", "*"]),
        (2, ["task", "show", "$0", "--plan", "$1"]),
        (6, ["agent", "spawn", "--skill", "x", '""']),
    ]


def test_extractor_reports_what_the_cli_does_not_have():
    for valid in ["board add|move|show", "review diff/check <id>", "plan", "--help"]:
        assert _problems(valid.split()) == [], valid
    for wrong, reported in [
        ("sync --check", "'sync' is not a command of 'trama'"),
        ("board drop <id>", "'drop' is not a command of 'trama board'"),
        ("plan new --from x", "'--from' is not an option of 'trama plan new'"),
        ("validate docs/spec", "'docs/spec' is not a doc_type of 'trama validate'"),
        ('plan new ""', "'trama plan new' takes no positional argument"),
    ]:
        assert _problems(wrong.split()) == [reported], wrong
