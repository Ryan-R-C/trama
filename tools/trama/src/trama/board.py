"""T-13: Kanban board (.trama/board.json).

A card only moves via the ``trama board move`` command, which checks
the transition against the roadmap table: one step at a time, forward
(the only move back is Review → In Progress), naming the missing
requirement.
"""

from __future__ import annotations

import datetime as _dt
import re
from pathlib import Path

from trama.contracts.board import Board, Card

# Transition table (column order = flow order).
TRANSITIONS: dict[str, str] = {
    "Ideas": "Briefing in docs/spec/00-briefing.md",
    "Spec": "Valid spec approval (gate 1)",
    "Plan": "Valid plan approval (gate 2)",
    "Approved": "Branch created with task ID in name",
    "In Progress": "`make check` green and PR open",
    "Review": "PR merged (gate 3)",
}

# The only move back (spec section 2.3): Review → In Progress, when the review has
# a BLOCKER finding or the pull request got a change request.
BACKWARD: dict[str, str] = {"Review": "In Progress"}


class BoardError(ValueError):
    """Transition rejected: message names the missing requirement."""


def _now() -> str:
    return _dt.datetime.now(_dt.UTC).astimezone().isoformat(timespec="seconds")


def _next_card_id(board: Board, plan: str) -> str:
    match = re.search(r"(\d{3})", Path(plan).stem)
    prefix = f"T-{match.group(1)}" if match else "T-000"
    n = 0
    for card in board.cards:
        if card.id.startswith(prefix):
            tail = card.id.rsplit("-", 1)[-1]
            if tail.isdigit():
                n = max(n, int(tail))
    return f"{prefix}-{n + 1}"


def load_board(path: Path) -> Board:
    return Board.model_validate_json(path.read_text(encoding="utf-8"))


def save_board(path: Path, board: Board) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(board.model_dump_json(indent=2) + "\n", encoding="utf-8")


def init_board(path: Path) -> Board:
    """Create initial board (if not exists) with the 7 columns."""
    if path.exists():
        return load_board(path)
    # Board requires at least one card (contract); the initial board gets
    # a welcome card that can be manually removed.
    board = Board(
        cards=[
            Card(
                id="T-000-1",
                title="Welcome — delete this card",
                column="Ideas",
                plan="docs/plans/000-welcome.md",
                updated_at=_now(),
            )
        ]
    )
    save_board(path, board)
    return board


def create_card(
    path: Path,
    title: str,
    plan: str,
    rn: list[str] | None = None,
    branch: str = "",
) -> Card:
    """Create a card in Ideas (one per task, rule when building the plan)."""
    board = load_board(path)
    card = Card(
        id=_next_card_id(board, plan),
        title=title,
        column="Ideas",
        plan=plan,
        rn=rn or [],
        branch=branch,
        updated_at=_now(),
    )
    board.cards.append(card)
    save_board(path, board)
    return card


def move_card(path: Path, card_id: str, to: str) -> Card:
    """Move the card one step forward, or back where section 2.3 allows it.

    Any other move is rejected naming the requirement that is missing.
    """
    board = load_board(path)
    card = next((c for c in board.cards if c.id == card_id), None)
    if card is None:
        raise BoardError(f"card {card_id} not found in board {path}")
    if to not in board.columns:
        raise BoardError(
            f"column '{to}' does not exist; valid columns: {', '.join(board.columns)}"
        )
    origin = card.column
    idx = board.columns.index(origin)
    if idx + 1 >= len(board.columns):
        raise BoardError(
            f"transition {origin} → {to} rejected: {origin} is the last column"
        )
    if board.columns[idx + 1] != to and BACKWARD.get(origin) != to:
        requirement = TRANSITIONS.get(origin, "transition not allowed")
        raise BoardError(
            f"transition {origin} → {to} rejected: missing {requirement}; "
            f"move to '{board.columns[idx + 1]}' first"
        )
    card.column = to
    card.updated_at = _now()
    save_board(path, board)
    return card


def transition_requirements() -> dict[str, str]:
    """Requirements to move each column forward (roadmap table)."""
    return dict(TRANSITIONS)


def show_board(path: Path, echo=None) -> None:
    """Print the board grouped by column (used by ``trama board show``)."""
    if echo is None:
        import click

        echo = click.echo
    board = load_board(path)
    for column in board.columns:
        cards = [c for c in board.cards if c.column == column]
        echo(f"\n{column} ({len(cards)})")
        for card in cards:
            echo(f"  [{card.id}] {card.title}")
