"""Board contract (Quadro)."""

from pydantic import BaseModel, Field, model_validator


class Card(BaseModel):
    """Cartão do quadro."""

    id: str = Field(..., description="ID da tarefa, ex: T-003-2")
    titulo: str = Field(..., description="Título do cartão")
    coluna: str = Field(..., description="Coluna atual")
    plano: str = Field(..., description="Caminho do plano")
    rn: list[str] = Field(
        default_factory=list, description="Regras de negócio relacionadas"
    )
    branch: str = Field(default="", description="Branch git")
    pr: str | None = Field(default=None, description="Link do PR")
    atualizado_em: str = Field(..., description="Timestamp ISO 8601")


class Board(BaseModel):
    """Quadro Kanban do projeto."""

    versao: int = Field(default=1, description="Versão do formato")
    colunas: list[str] = Field(
        default=["Ideias", "Spec", "Plano", "Aprovado", "Fazendo", "Revisão", "Feito"],
        description="Ordem das colunas",
    )
    cartoes: list[Card] = Field(default_factory=list, description="Cartões ativos")

    @model_validator(mode="after")
    def validate_board(self) -> "Board":
        required_cols = {
            "Ideias",
            "Spec",
            "Plano",
            "Aprovado",
            "Fazendo",
            "Revisão",
            "Feito",
        }
        missing = required_cols - set(self.colunas)
        if missing:
            raise ValueError(
                f"colunas deve conter ao menos: {', '.join(sorted(required_cols))}"
            )
        if not self.cartoes:
            raise ValueError("cartoes deve conter ao menos um cartão")
        return self
