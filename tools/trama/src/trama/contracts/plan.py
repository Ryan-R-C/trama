"""Plan contract (docs/plans/NNN-slug.md frontmatter)."""

from pydantic import BaseModel, Field, field_validator


class Task(BaseModel):
    """Tarefa individual de um plano."""

    id: str = Field(..., description="ID da tarefa, ex: T-003-1")
    titulo: str = Field(..., description="Título da tarefa")
    camada: str = Field(
        ..., description="Camada: model | repository | service | controller | view"
    )
    arquivos: list[str] = Field(
        ..., description="Lista de arquivos permitidos (aceita glob)"
    )
    aceite: list[str] = Field(default_factory=list, description="Critérios de aceite")
    testes: list[str] = Field(
        default_factory=list, description="Nomes dos testes de RN"
    )

    @field_validator("camada")
    @classmethod
    def validate_camada(cls, v: str) -> str:
        allowed = {"model", "repository", "service", "controller", "view"}
        if v not in allowed:
            raise ValueError(f"camada deve ser um de: {', '.join(sorted(allowed))}")
        return v


class Plan(BaseModel):
    """Plano de tarefas gerado a partir de uma especificação aprovada."""

    id: str = Field(..., description="ID do plano")
    titulo: str = Field(..., description="Título do plano")
    spec_sha256: str = Field(..., description="SHA-256 do spec aprovado")
    rn: list[str] = Field(
        default_factory=list, description="Regras de negócio implementadas"
    )
    tarefas: list[Task] = Field(..., description="Tarefas do plano")
    riscos: list[str] = Field(default_factory=list, description="Riscos identificados")
