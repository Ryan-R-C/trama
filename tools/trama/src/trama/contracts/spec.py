"""Spec contract (docs/spec/ collection)."""

from pydantic import BaseModel, Field, field_validator


class RegraNegocio(BaseModel):
    """Uma regra de negócio numerada."""

    id: str = Field(..., description="RN-XXX")
    regra: str = Field(..., description="Descrição da regra")
    exemplo: str = Field(..., description="Exemplo concreto")
    teste_esperado: str = Field(..., description="Nome do teste esperado")
    origem: str = Field(..., description="Origem: entrevista | arquivo:linha")

    @field_validator("id")
    @classmethod
    def validate_rn_id(cls, v: str) -> str:
        import re

        if not re.match(r"^RN-\d{1,3}$", v):
            raise ValueError("id deve seguir o padrão RN-XXX (ex: RN-001)")
        return v


class Spec(BaseModel):
    """Especificação completa do projeto/feature."""

    versao: int = Field(default=1, description="Versão do formato")
    briefing: str = Field(..., description="Pedido original")
    objetivos: list[str] = Field(..., description="Objetivos em ordem de prioridade")
    publico: str = Field(default="", description="Público-alvo")
    prazo: str = Field(default="", description="Prazo estimado")
    suposicoes: list[str] = Field(default_factory=list, description="Suposições")
    regras: list[RegraNegocio] = Field(
        default_factory=list, description="Regras de negócio"
    )
    fora_de_escopo: list[str] = Field(
        default_factory=list, description="Fora de escopo"
    )

    @field_validator("briefing")
    @classmethod
    def validate_briefing(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("briefing é obrigatório")
        return v

    @field_validator("objetivos")
    @classmethod
    def validate_objetivos(cls, v: list[str]) -> list[str]:
        if not v:
            raise ValueError("objetivos deve conter ao menos um item")
        return v
