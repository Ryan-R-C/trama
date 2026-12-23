"""Every text file the package reads or writes is UTF-8.

Without ``encoding=``, Python uses the locale's encoding, which is cp1252 on
most Windows machines: a board or plan with a title such as "Índice" is then
read as garbage, or fails with UnicodeDecodeError.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1].parent / "tools" / "trama" / "src" / "trama"
TEXT_CALLS = {"read_text", "write_text", "open"}


def _calls_without_encoding(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
        if name not in TEXT_CALLS:
            continue
        keywords = {k.arg for k in node.keywords}
        mode = next(
            (a.value for a in node.args[1:2] if isinstance(a, ast.Constant)), ""
        )
        if "encoding" in keywords or "b" in str(mode):
            continue
        found.append(f"{path.name}:{node.lineno} {name}()")
    return found


@pytest.mark.parametrize("path", sorted(SRC.rglob("*.py")), ids=lambda p: p.name)
def test_text_io_names_utf8(path: Path) -> None:
    assert _calls_without_encoding(path) == []


def test_show_task_status_reads_a_non_ascii_board(tmp_path: Path) -> None:
    from trama.contracts.board import Board, Card
    from trama.contracts.plan import Plan, Task
    from trama.implementar import show_task_status

    board = Board(
        cards=[
            Card(
                id="T-001-1",
                title="Índice de usuários — revisão",
                column="Review",
                plan="docs/plans/001-plano.md",
                updated_at="2026-12-22T00:00:00+00:00",
            )
        ]
    )
    board_path = tmp_path / "board.json"
    board_path.write_bytes(board.model_dump_json().encode("utf-8"))
    plan = Plan(
        id="001",
        title="plano",
        spec_sha256="a" * 64,
        tasks=[Task(id="T-001-1", title="Índice", layer="model", files=["x.py"])],
    )

    assert show_task_status("T-001-1", plan, board_path)["status"] == "Review"
