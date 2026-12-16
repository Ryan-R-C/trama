"""Skill trama-quadro: Kanban board of the project (T-13).

The logic lives in ``trama.board`` (commands ``trama board *``); this
skill re-exports the essentials for whoever calls it as a skill.
"""

from trama.board import (  # noqa: F401
    create_card,
    init_board,
    load_board,
    move_card,
    show_board,
    transition_requirements,
)
