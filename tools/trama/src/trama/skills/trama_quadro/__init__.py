"""Skill trama-quadro: quadro Kanban do projeto (T-13).

A lógica vive em ``trama.board`` (comandos ``trama board *``); esta
skill re-exporta o essencial para quem a chama como skill.
"""

from trama.board import (  # noqa: F401
    create_card,
    init_board,
    load_board,
    move_card,
)
