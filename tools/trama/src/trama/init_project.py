"""T-21: ``trama init`` as a module (engine reused by CLI).

``init_project`` is the engine for ``trama init``: extracts spec from
briefing, generates plan (``docs/plans/NNN-slug.md`` with frontmatter and
spec hash), writes fastapi-mvc skeleton (T-20) and initializes board
in ``.trama/board.json``. Idempotent: running again skips plan number
and reuses existing board.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from trama.board import init_board
from trama.contracts.spec import Spec
from trama.plans import create_plan, write_plan_file
from trama.skills.trama_arquitetura import generate_skeleton
from trama.skills.trama_entrevista import extract_spec_from_briefing


@dataclass(frozen=True)
class InitResult:
    """Summary of what ``init_project`` created."""

    spec: Spec
    plan_path: Path
    board_path: Path
    files: tuple[str, ...]


def init_project(dest: Path, briefing_path: Path, name: str) -> InitResult:
    """Generate complete project in ``dest`` from briefing."""
    dest = Path(dest)
    spec = extract_spec_from_briefing(Path(briefing_path), name)

    plans_dir = dest / "docs" / "plans"
    plan = create_plan(spec, plans_dir, title=name)
    plan_path = write_plan_file(plan, plans_dir)

    files = generate_skeleton(spec, name)
    for rel, content in files.items():
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    board_path = dest / ".trama" / "board.json"
    init_board(board_path)

    return InitResult(
        spec=spec,
        plan_path=plan_path,
        board_path=board_path,
        files=tuple(sorted(files)),
    )
