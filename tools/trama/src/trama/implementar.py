"""T-22: task status for the `trama-implementar` skill.

The code of a task is written by the agent that runs `trama-implementar`,
tests first (RN-602) and only inside the task's files (RN-604). The CLI
only reads the task from the approved plan and its column on the board,
so the skill starts from facts instead of guesses.
"""

from __future__ import annotations

from pathlib import Path

from trama.contracts.plan import Plan


def show_task_status(task_id: str, plan: Plan, board_path: Path | None = None) -> dict:
    """Return task status from plan and board.

    If board is None, status is based only on plan (not implemented = pending,
    implemented = done).
    """
    task = next((t for t in plan.tasks if t.id == task_id), None)
    if not task:
        return {
            "found": False,
            "error": f"Task {task_id} not found in plan",
        }

    status = "pending"
    if board_path and board_path.exists():
        import json

        board = json.loads(board_path.read_text(encoding="utf-8"))
        card = next(
            (c for c in board.get("cards", []) if c.get("id") == task_id),
            None,
        )
        if card:
            status = card.get("column", "pending")

    return {
        "found": True,
        "id": task.id,
        "title": task.title,
        "layer": task.layer,
        "files": task.files,
        "acceptance": task.acceptance,
        "tests": task.tests,
        "status": status,
    }
