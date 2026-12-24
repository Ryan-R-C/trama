"""T-21: ``trama init`` as a module (engine reused by CLI).

``init_project`` creates the product scaffold: it copies the briefing,
unchanged, to ``docs/spec/00-briefing.md`` (the interview reads it and
fills the gaps), initializes the board in ``.trama/board.json`` and declares the
plugin in ``.claude/settings.json`` (RN-909). It writes no application code
(RN-103, RN-904).

It does not derive objectives, rules or a plan from the briefing: those
come from the ``trama-entrevista``, ``trama-regras`` and ``trama-plano``
skills, which ask the human what the briefing leaves open.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from trama.board import init_board
from trama.plugin_declaration import check_settings, declare_plugin


@dataclass(frozen=True)
class InitResult:
    """Summary of what ``init_project`` created."""

    briefing_path: Path
    board_path: Path
    settings_path: Path
    warnings: list[str]


def init_project(dest: Path, briefing_path: Path) -> InitResult:
    """Create the scaffold in ``dest`` from the briefing file."""
    dest = Path(dest)
    source = Path(briefing_path)
    if not source.is_file():
        raise FileNotFoundError(f"Briefing not found: {source}")
    # RN-706: a settings file that cannot be merged stops before any write.
    settings_path = dest / ".claude" / "settings.json"
    check_settings(settings_path)

    target_briefing = dest / "docs" / "spec" / "00-briefing.md"
    if not target_briefing.exists():
        target_briefing.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target_briefing)

    board_path = dest / ".trama" / "board.json"
    init_board(board_path)
    warnings = declare_plugin(settings_path)

    return InitResult(
        briefing_path=target_briefing,
        board_path=board_path,
        settings_path=settings_path,
        warnings=warnings,
    )
