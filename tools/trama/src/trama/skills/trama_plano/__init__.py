"""Skill trama-plano: gera planos a partir da spec aprovada (T-11).

A lógica vive em ``trama.plans`` (comando ``trama plan new``); esta
skill re-exporta a geração para quem a chama como skill.
"""

from trama.plans import create_plan  # noqa: F401
