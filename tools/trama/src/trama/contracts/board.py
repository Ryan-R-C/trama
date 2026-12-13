"""Board contract (Quadro)."""

from pydantic import BaseModel, Field
from typing import List, Literal


class Card(BaseModel):
    """Cartão do quadro."""
    id: str = Field(..., description="ID da tarefa, ex: T-003-2")
    titulo: str = Field(..., description="Título do cartão")
    coluna: str = Field(..., description="Coluna atual")
    plano: str = Field(..., description="Caminho do plano")
    rn: List[str] = Field(default_factory=list, description="Regras de negócio relacionadas")
    branch: str = Field(default="", description="Branch git")
    pr: str | None = Field(default=None, description="Link do PR")
    atualizado_em: str = Field(..., description="Timestamp ISO 8601")


class Board(BaseModel):
    """Quadro Kanban do projeto."""
    versao: int = Field(1, description="Versão do formato")
    colunas: List[str] = Field(
        default=["Ideias", "Spec", "Plano", "Aprovado", "Fazendo", "Revisão", "Feito"],
        description="Ordem das colunas"
    )
    cartoes: List[Card] = Field(default_factory=list, description="Cartões ativos")
