# Formato de Saída do Skill `trama-quadro`

## Estrutura de Configuração do Quadro: `docs/board.json`

```json
{
  "versao": 1,
  "colunas": ["Ideias", "Spec", "Plano", "Aprovado", "Fazendo", "Revisão", "Feito"],
  "transicoes_permitidas": [
    ["Ideias", "Spec"],
    ["Spec", "Plano"],
    ["Plano", "Aprovado"],
    ["Plano", "Fazendo"],
    ["Fazendo", "Revisão"],
    ["Revisão", "Aprovado"],
    ["Aprovado", "Feito"]
  ],
  "regras_especiais": {
    "impedir_voltar_de_feito": true,
    "permitir_pular_etapas": false
  }
}
```

## Relatório de Movimento de Cartão (Console)

### Sucesso

```
=== Movimento de Cartão ===
Cartão: T-003-1 "Campo de limite no model e migração"
De: Ideias → Para: Spec
Usuário: Ryan Costa
✅ Transição permitida e registrada
Histórico: 2026-12-14T16:40:00-03:00 | Ryan Costa | Ideias → Spec
```

### Falha

```
❌ Movimento de Cartão Recusado
Cartão: T-003-1
De: Feito → Para: Fazendo
Motivo: Cartão em coluna "Feito" não pode ser movido para "Fazendo" (já concluído).
Transições permitidas de "Feito": None
```
