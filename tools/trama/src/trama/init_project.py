"""T-21: ``trama init`` as a module (engine reused by CLI).

``init_project`` creates the product scaffold: it copies the briefing,
unchanged, to ``docs/spec/00-briefing.md`` (the interview reads it and
fills the gaps), writes the fastapi-mvc skeleton (T-20) and initializes
the board in ``.trama/board.json``.

It does not derive objectives, rules or a plan from the briefing: those
come from the ``trama-entrevista``, ``trama-regras`` and ``trama-plano``
skills, which ask the human what the briefing leaves open.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from trama.board import init_board
from trama.skills.trama_arquitetura import generate_skeleton


@dataclass(frozen=True)
class InitResult:
    """Summary of what ``init_project`` created."""

    briefing_path: Path
    board_path: Path
    files: tuple[str, ...]


def init_project(dest: Path, briefing_path: Path, name: str) -> InitResult:
    """Create the scaffold in ``dest`` from the briefing file."""
    dest = Path(dest)
    source = Path(briefing_path)
    if not source.is_file():
        raise FileNotFoundError(f"Briefing not found: {source}")

    target_briefing = dest / "docs" / "spec" / "00-briefing.md"
    if not target_briefing.exists():
        target_briefing.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target_briefing)

    files = generate_skeleton(name)
    for rel, content in files.items():
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    board_path = dest / ".trama" / "board.json"
    init_board(board_path)

    return InitResult(
        briefing_path=target_briefing,
        board_path=board_path,
        files=tuple(sorted(files)),
    )
