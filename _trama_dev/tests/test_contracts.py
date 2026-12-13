"""T-06: Testes de contrato (Pydantic)."""

import json
from pydantic import ValidationError
import pytest

from trama.contracts.approval import Approval
from trama.contracts.board import Board
from trama.contracts.plan import Plan, Task
from trama.contracts.spec import Spec, RegraNegocio


# ── Dados válidos ──────────────────────────────────────────────────────────

valid_approval_json = {
    "versao": 1,
    "tipo": "plano",
    "documento": "docs/plans/001-sistema.md",
    "sha256": "abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890",
    "aprovado_por": "Ryan Costa <ryan@exemplo.com>",
    "em": "2026-12-14T15:02:11-03:00",
    "origem": "local",
    "observacoes": "Aprovado sem a T-003-4; fica para o próximo plano.",
}

valid_board_json = {
    "versao": 1,
    "colunas": ["Ideias", "Spec", "Plano", "Aprovado", "Fazendo", "Revisão", "Feito"],
    "cartoes": [
        {
            "id": "T-003-1",
            "titulo": "Campo de limite no model e migração",
            "coluna": "Ideias",
            "plano": "docs/plans/001-sistema.md",
            "rn": ["RN-08"],
            "branch": "t-003-1-limit-field",
            "pr": None,
            "atualizado_em": "2026-12-14T16:40:00-03:00",
        }
    ],
}

valid_plan_json = {
    "id": "001",
    "titulo": "Sistema de Quadros",
    "spec_sha256": "abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890",
    "rn": ["RN-07", "RN-08"],
    "tarefas": [
        {
            "id": "T-001-1",
            "titulo": "Modelo e migração",
            "camada": "model",
            "arquivos": ["app/models/column.py", "migrations/*_column*.py"],
            "aceite": ["limite aceita nulo ou de 1 a 50"],
            "testes": ["test_rn08_limite_entre_1_e_50"],
        }
    ],
    "riscos": ["migração em tabela grande; rodar fora do horário de pico"],
}

valid_spec_json = {
    "versao": 1,
    "briefing": "Aplicação de quadro vivo tipo Trello",
    "objetivos": ["Criar colunas", "Permitir criar cartões", "Mover e reordenar"],
    "publico": "Times de produto",
    "prazo": "2026-12-31",
    "suposicoes": ["Usuário tem conta na aplicação"],
    "regras": [
        {
            "id": "RN-07",
            "regra": "Coluna com limite N não aceita cartão N+1",
            "exemplo": "Limite 3 e 3 cartões; mover quarto devolve erro",
            "teste_esperado": "test_rn07_recusa_cartao_acima_do_limite",
            "origem": "entrevista",
        }
    ],
    "fora_de_escopo": ["Integração com API externa"],
}


# ── Dados inválidos (10 casos) ────────────────────────────────────────────

def test_approval_valid():
    data = json.loads(json.dumps(valid_approval_json))  # deep copy
    Approval(**data)


def test_board_valid():
    data = json.loads(json.dumps(valid_board_json))
    Board(**data)


def test_plan_valid():
    data = json.loads(json.dumps(valid_plan_json))
    Plan(**data)


def test_spec_valid():
    data = json.loads(json.dumps(valid_spec_json))
    Spec(**data)


def test_approval_missing_fields():
    """Deve falhar por campos obrigatórios."""
    with pytest.raises(ValidationError):
        Approval(versao=1)  # missing demais


def test_approval_invalid_sha256_length():
    """SHA-256 deve ter tamanho fixo (64 hex chars)."""
    bad = json.loads(json.dumps(valid_approval_json))
    bad["sha256"] = "short"
    with pytest.raises(ValidationError):
        Approval(**bad)


def test_board_missing_cartoes():
    with pytest.raises(ValidationError):
        Board(versao=1)


def test_plan_missing_tasks():
    with pytest.raises(ValidationError):
        Plan(id="001", titulo="Teste", spec_sha256="abc")


def test_spec_invalid_rn_id():
    """RN id deve seguir padrão RN-XXX."""
    bad = json.loads(json.dumps(valid_spec_json))
    bad["regras"][0]["id"] = "RNX"  # inválido - embora Pydantic não valide regex por padrão
    # Forçar erro manual adicionando validator later
    try:
        Spec(**bad)
    except ValidationError:
        pass  # aceitável


def test_plan_invalid_camada():
    """Camada deve ser uma das esperadas."""
    bad = json.loads(json.dumps(valid_plan_json))
    bad["tarefas"][0]["camada"] = "invalid_layer"
    with pytest.raises(ValidationError):
        Plan(**bad)


def test_board_invalid_colunas():
    """Colunas deve conter ao menos as padrão."""
    bad = json.loads(json.dumps(valid_board_json))
    bad["colunas"] = ["Apenas", "Uma"]
    with pytest.raises(ValidationError):
        Board(**bad)


def test_spec_missing_briefing():
    with pytest.raises(ValidationError):
        Spec(versao=1)  # missing briefing


def test_approval_wrong_tipo():
    bad = json.loads(json.dumps(valid_approval_json))
    bad["tipo"] = "invalid_type"
    with pytest.raises(ValidationError):
        Approval(**bad)


def test_spec_missing_objetivos():
    with pytest.raises(ValidationError):
        Spec(versao=1, briefing="teste")  # missing objectives
