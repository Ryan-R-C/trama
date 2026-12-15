"""T-13: quadro Kanban (.trama/board.json).

O cartão só se move pelo comando ``trama board move``, que confere a
transição contra a tabela do roadmap: um passo por vez, para frente,
nomeando a exigência que falta.
"""

from __future__ import annotations

import datetime as _dt
import re
from pathlib import Path

from trama.contracts.board import Board, Card

# Tabela de transições (ordem das colunas = ordem do fluxo).
TRANSITIONS: dict[str, str] = {
    "Ideias": "Briefing em docs/spec/00-briefing.md",
    "Spec": "Aprovação válida da spec (portão 1)",
    "Plano": "Aprovação válida do plano (portão 2)",
    "Aprovado": "Branch criada com o ID da tarefa no nome",
    "Fazendo": "`make check` verde e PR aberto",
    "Revisão": "PR mesclado (portão 3)",
}


class BoardError(ValueError):
    """Transição recusada: mensagem nomeia a exigência que falta."""


def _now() -> str:
    return _dt.datetime.now(_dt.UTC).astimezone().isoformat(timespec="seconds")


def _next_card_id(board: Board, plano: str) -> str:
    match = re.search(r"(\d{3})", Path(plano).stem)
    prefix = f"T-{match.group(1)}" if match else "T-000"
    n = 0
    for card in board.cartoes:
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
    """Cria o quadro inicial (se não existir) com as 7 colunas."""
    if path.exists():
        return load_board(path)
    # Board exige ao menos um cartão (contrato); o quadro inicial recebe
    # um cartão de boas-vindas que pode ser removido manualmente.
    board = Board(
        cartoes=[
            Card(
                id="T-000-1",
                titulo="Boas-vindas — apague este cartão",
                coluna="Ideias",
                plano="docs/plans/000-boas-vindas.md",
                atualizado_em=_now(),
            )
        ]
    )
    save_board(path, board)
    return board


def create_card(
    path: Path,
    titulo: str,
    plano: str,
    rn: list[str] | None = None,
    branch: str = "",
) -> Card:
    """Cria um cartão em Ideias (um por tarefa, regra ao montar o plano)."""
    board = load_board(path)
    card = Card(
        id=_next_card_id(board, plano),
        titulo=titulo,
        coluna="Ideias",
        plano=plano,
        rn=rn or [],
        branch=branch,
        atualizado_em=_now(),
    )
    board.cartoes.append(card)
    save_board(path, board)
    return card


def move_card(path: Path, card_id: str, para: str) -> Card:
    """Move o cartão um passo para a frente, ou recusa nomeando a exigência."""
    board = load_board(path)
    card = next((c for c in board.cartoes if c.id == card_id), None)
    if card is None:
        raise BoardError(f"cartão {card_id} não encontrado no quadro {path}")
    if para not in board.colunas:
        raise BoardError(
            f"coluna '{para}' não existe; colunas válidas: {', '.join(board.colunas)}"
        )
    origem = card.coluna
    idx = board.colunas.index(origem)
    if idx + 1 >= len(board.colunas) or board.colunas[idx + 1] != para:
        exigencia = TRANSITIONS.get(origem, "transição não permitida")
        raise BoardError(
            f"transição {origem} → {para} recusada: falta {exigencia}; "
            f"mova para '{board.colunas[idx + 1] if idx + 1 < len(board.colunas) else '-'}' primeiro"
        )
    card.coluna = para
    card.atualizado_em = _now()
    save_board(path, board)
    return card


def transition_requirements() -> dict[str, str]:
    """Exigência de saída de cada coluna (tabela do roadmap)."""
    return dict(TRANSITIONS)
