"""Approval contract (RN-503)."""

from datetime import datetime, timezone
from pydantic import BaseModel, Field, field_validator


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

    @field_validator("sha256")
    @classmethod
    def validate_sha256(cls, v: str) -> str:
        if len(v) != 64:
            raise ValueError("sha256 deve ter exatamente 64 caracteres hexadecimais")
        try:
            bytes.fromhex(v)
        except ValueError:
            raise ValueError("sha256 deve ser hexadecimal válido")
        return v

    @field_validator("tipo")
    @classmethod
    def validate_tipo(cls, v: str) -> str:
        allowed = {"spec", "plano", "pr"}
        if v not in allowed:
            raise ValueError(f"tipo deve ser um de: {', '.join(sorted(allowed))}")
        return v
