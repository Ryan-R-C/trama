"""Approval contract (RN-503)."""

from datetime import datetime, timezone
from pydantic import BaseModel, Field


class Approval(BaseModel):
    """Aprovação humana de um spec, plano ou PR."""
    versao: int = Field(..., description="Versão da aprovação")
    tipo: str = Field("plano", description="spec | plano | pr")
    documento: str = Field(..., description="Caminho do documento")
    sha256: str = Field(..., description="Hash SHA-256 normalizado (LF, sem espaços no fim)")
    aprovado_por: str = Field(..., description="Nome e e-mail do aprovador")
    em: str = Field(..., description="Timestamp ISO 8601")
    origem: str = Field(..., description="local | github-label | runner")
    observacoes: str = Field(default="", description="Observações")
