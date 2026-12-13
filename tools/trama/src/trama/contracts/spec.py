"""Spec contract (docs/spec/ collection)."""

from pydantic import BaseModel, Field
from typing import List, Optional


class RegraNegocio(BaseModel):
    """Uma regra de negócio numerada."""
    id: str = Field(..., description="RN-XXX")
    regra: str = Field(..., description="Descrição da regra")
    exemplo: str = Field(..., description="Exemplo concreto")
    teste_esperado: str = Field(..., description="Nome do teste esperado")
    origem: str = Field(..., description="Origem: entrevista | arquivo:linha")


class Spec(BaseModel):
    """Especificação completa do projeto/feature."""
    versao: int = Field(1, description="Versão do formato")
    briefing: str = Field(..., description="Pedido original")
    objetivos: List[str] = Field(..., description="Objetivos em ordem de prioridade")
    publico: str = Field(default="", description="Público-alvo")
    prazo: str = Field(default="", description="Prazo estimado")
    suposicoes: List[str] = Field(default_factory=list, description="Suposições")
    regras: List[RegraNegocio] = Field(default_factory=list, description="Regras de negócio")
    fora_de_escopo: List[str] = Field(default_factory=list, description="Fora de escopo")
