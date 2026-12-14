#!/usr/bin/env python3
"""Hook: Validar transicao de quadro Kanban.

Este hook impede edicoes nao autorizadas no quadro Kanban.
Ele e invocado pelo sandbox do Claude Code via .claude/settings.json
e verifica se a transicao de cartao solicitada e permitida pela
tabela de transicoes do T-13.

Uso: O hook recebe variaveis de ambiente ACTION, FILE_PATH, CARD_ID,
FROM_COLUMN, TO_COLUMN. Retorna 0 se permitida, 1 se bloqueada.
"""

import json
import os
import sys

# Tabela de transicoes permitidas (do T-13 / Board contract)
# De -> {Para: True/False}
TRANSITIONS = {
    "Ideias": {"Spec": True, "Plano": False, "Aprovado": False, "Fazendo": False, "Revisao": False, "Feito": False},
    "Spec": {"Ideias": False, "Plano": True, "Aprovado": False, "Fazendo": False, "Revisao": False, "Feito": False},
    "Plano": {"Ideias": False, "Spec": False, "Aprovado": True, "Fazendo": True, "Revisao": False, "Feito": False},
    "Aprovado": {"Ideias": False, "Spec": False, "Plano": False, "Aprovado": False, "Fazendo": True, "Revisao": False, "Feito": True},
    "Fazendo": {"Ideias": False, "Spec": False, "Plano": False, "Aprovado": False, "Fazendo": False, "Revisao": True, "Feito": False},
    "Revisao": {"Ideias": False, "Spec": False, "Plano": False, "Aprovado": False, "Fazendo": False, "Revisao": False, "Feito": False},
    "Feito": {"Ideias": False, "Spec": False, "Plano": False, "Aprovado": False, "Fazendo": False, "Revisao": False, "Feito": False},
}


def main():
    # Ler variaveis de ambiente
    action = os.environ.get("ACTION", "edit")
    file_path = os.environ.get("FILE_PATH", "")
    card_id = os.environ.get("CARD_ID", "")
    from_column = os.environ.get("FROM_COLUMN", "")
    to_column = os.environ.get("TO_COLUMN", "")

    # Se nao ha informacao de coluna, permitir (nao e uma transicao de quadro)
    if not from_column or not to_column:
        sys.exit(0)

    # Verificar se eh uma transicao valida
    if from_column in TRANSITIONS and to_column in TRANSITIONS[from_column]:
        allowed = TRANSITIONS[from_column][to_column]
    else:
        allowed = False

    # Se nao encontrou a transicao, bloquear
    if from_column not in TRANSITIONS or to_column not in TRANSITIONS[from_column]:
        allowed = False

    if allowed:
        sys.exit(0)  # Permitir edicao
    else:
        # Bloquear e imprimir motivo
        print(f"❌ Movimento de cartao bloqueado: {card_id or ''} de '{from_column}' para '{to_column}' nao e permitido.")
        sys.exit(1)


if __name__ == "__main__":
    main()