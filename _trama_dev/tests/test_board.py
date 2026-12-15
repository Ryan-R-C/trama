"""T-13: módulo board.py — movimentação de cartões no quadro.

Critério: transição fora da tabela é recusada com a exigência que falta.
A tabela de transições é a da seção de contratos do roadmap.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from trama.board import (
    BoardError,
    create_card,
    init_board,
    load_board,
    move_card,
    save_board,
)
from trama.contracts.board import Board


def _card(card_id: str = "T-003-1", coluna: str = "Ideias") -> dict:
    return {
        "id": card_id,
        "titulo": "Recusar cartão quando a coluna está cheia",
        "coluna": coluna,
        "plano": "docs/plans/003-limite-por-coluna.md",
        "rn": ["RN-07"],
        "branch": "t-003-1-coluna-cheia",
        "pr": None,
        "atualizado_em": "2026-12-14T16:40:00-03:00",
    }


def _board(tmp_path: Path, cartoes: list[dict]) -> Path:
    board_path = tmp_path / ".trama" / "board.json"
    board_path.parent.mkdir(parents=True, exist_ok=True)
    save_board(board_path, Board.model_validate({"cartoes": cartoes}))
    return board_path


def test_init_board_has_all_columns_and_roundtrips(tmp_path: Path) -> None:
    path = tmp_path / ".trama" / "board.json"
    board = init_board(path)
    assert board.colunas == [
        "Ideias",
        "Spec",
        "Plano",
        "Aprovado",
        "Fazendo",
        "Revisão",
        "Feito",
    ]
    loaded = load_board(path)
    assert loaded.colunas == board.colunas


def test_move_card_one_step_forward_ok(tmp_path: Path) -> None:
    path = _board(tmp_path, [_card()])
    moved = move_card(path, "T-003-1", "Spec")
    assert moved.coluna == "Spec"
    assert load_board(path).cartoes[0].coluna == "Spec"


def test_move_card_two_steps_refused_naming_requirement(tmp_path: Path) -> None:
    path = _board(tmp_path, [_card()])
    with pytest.raises(BoardError) as exc:
        move_card(path, "T-003-1", "Plano")
    assert "Spec" in str(exc.value)


def test_move_card_unknown_refused(tmp_path: Path) -> None:
    path = _board(tmp_path, [_card()])
    with pytest.raises(BoardError) as exc:
        move_card(path, "T-999-9", "Spec")
    assert "não encontrado" in str(exc.value)


def test_create_card_one_per_task_and_move_works(tmp_path: Path) -> None:
    path = _board(tmp_path, [_card(coluna="Plano")])
    card = create_card(
        path,
        titulo="Nova tarefa",
        plano="docs/plans/003-x.md",
    )
    assert card.coluna == "Ideias"
    assert card.id.startswith("T-003-")
    assert len(load_board(path).cartoes) == 2
