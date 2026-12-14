"""Skill trama-quadro: Gerencia o quadro Kanban do projeto."""

from datetime import datetime, timezone
from trama.contracts.board import Board, Card


def init_board(project_name: str = "MinhaAplicacao") -> Board:
    """Inicializa um quadro Kanban padrão com colunas e cartão inicial."""
    colunas = ["Ideias", "Spec", "Plano", "Aprovado", "Fazendo", "Revisão", "Feito"]
    
    cartao = Card(
        id="T-001",
        titulo=f"Iniciar projeto {project_name}",
        coluna="Ideias",
        plano=f"docs/plans/001-{project_name.lower()}.md",
        atualizado_em=datetime.now(timezone.utc).isoformat()
    )

    return Board(
        colunas=colunas,
        cartoes=[cartao]
    )
