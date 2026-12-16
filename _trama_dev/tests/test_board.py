"""T-13: board tests."""

from __future__ import annotations

import pytest
from trama.board import BoardError, init_board, move_card
from trama.contracts.board import Board, Card


def test_init_board_creates_columns(tmp_path):
    path = tmp_path / "board.json"
    board = init_board(path)
    assert path.exists()
    assert board.columns == [
        "Ideas",
        "Spec",
        "Plan",
        "Approved",
        "In Progress",
        "Review",
        "Done",
    ]
    assert len(board.cards) >= 1


def test_move_card_advances_one_column(tmp_path):
    path = tmp_path / "board.json"
    board = init_board(path)
    card = board.cards[0]
    card.column = "Ideas"
    moved = move_card(path, card.id, "Spec")
    assert moved.column == "Spec"


def test_move_card_rejects_skip(tmp_path):
    path = tmp_path / "board.json"
    board = init_board(path)
    card = board.cards[0]
    card.column = "Ideas"
    with pytest.raises(BoardError, match="missing"):
        move_card(path, card.id, "Plan")


def test_move_card_rejects_unknown_column(tmp_path):
    path = tmp_path / "board.json"
    board = init_board(path)
    card = board.cards[0]
    card.column = "Ideas"
    with pytest.raises(BoardError, match="does not exist"):
        move_card(path, card.id, "Fake")


def test_board_cards_keys():
    board = Board(
        version=1,
        columns=["Ideas", "Spec", "Plan", "Approved", "In Progress", "Review", "Done"],
        cards=[
            Card(
                id="T-001-1",
                title="card",
                column="Ideas",
                plan="docs/plans/001-plano.md",
                updated_at="2024-01-01T00:00:00Z",
            )
        ],
    )
    assert board.cards[0].column == "Ideas"
    assert board.cards[0].plan == "docs/plans/001-plano.md"


def test_board_show_output(tmp_path, capsys):
    from trama.board import show_board

    path = tmp_path / "board.json"
    init_board(path)
    show_board(path)
    captured = capsys.readouterr()
    assert "Ideas" in captured.out
    assert "Spec" in captured.out
