# Skill: Trama-Quadro

## Trigger
> Use quando precisar gerenciar o estado dos cartões em um quadro Kanban (colunas, transições, movimentação). O skill `trama-quadro` lê o estado atual do quadro e processa movimentos de cartão entre colunas, validando regras de negócio e requisitos de transição.

## Comportamento
O skill `trama-quadro` recebe uma transição de cartão e produz:
1. **Validação de Transição** — verificar se o movimento de cartão de coluna A para coluna B é permitido pelas regras do quadro.
2. **Atualização de Estado** — atualizar a posição do cartão no quadro (registrar `coluna_anterior`, `coluna_nova`, `timestamp`, `usuario`).
3. **Registro de Histórico** — manter log de todas as transições realizadas (quemMoveu, quando, de onde para onde).
4. **Impedimentos** — detectar se a transição está bloqueada (ex: cartão em coluna "Feito" não pode ser movido para "Fazendo" sem desmarcar).
5. **Relatório de Métricas** — opcionalmente gerar estatísticas sobre tempos de permanência em colunas, throughput, WIP (Work in Progress) limit violations.

O skill deve:
- Ler a configuração do quadro (colunas permitidas e regras de transição) do `Board` Pydantic (já implantado na T-06).
- Receber entrada: `id_do_cartão`, `de_coluna`, `para_coluna`, `usuario` (opcional).
- Validar a transição contra as regras permitidas.
- Se válida: atualizar o cartão no Board e registrar no histórico.
- Se inválida: retornar erro com motivo da recusa e transições permitidas.
- Salvar o estado atualizado do Board (opcional: persistir em arquivo ou banco).
- Gerar relatório de status no console.

## Entrada Esperada
- `id_do_cartão`: identificador do cartão (ex: "T-003-1").
- `de_coluna`: coluna de origem (deve estar na configuração do quadro).
- `para_coluna`: coluna de destino (deve estar na configuração do quadro).
- `usuario` (opcional): nome do usuário que está movendo o cartão.
- Caminho para a configuração do quadro (padrão: `docs/board.json` ou `docs/board.md`).

## Saída Esperada
- **Sucesso:** Relatório de status no console:
  ```
  === Movimento de Cartão ===
  Cartão: T-003-1 "Campo de limite no model e migração"
  De: Ideias → Para: Spec
  Usuário: Ryan Costa
  ✅ Transição permitida e registrada
  Histórico: 2026-12-14T16:40:00-03:00 | Ryan Costa | Ideias → Spec
  ```
- **Falha:** Erro no console com motivo:
  ```
  ❌ Movimento de Cartão Recusado
  Cartão: T-003-1
  De: Feito → Para: Fazendo
  Motivo: Cartão em coluna "Feito" não pode ser movido para "Fazendo" (já concluído).
  Transições permitidas: None
  ```

## Exemplo de Uso

```bash
# Mover cartão de coluna
trama quadro --id T-003-1 --de Ideias --para Spec --usuario "Ryan Costa"

# Saída esperada:
# === Movimento de Cartão ===
# Cartão: T-003-1 "Campo de limite no model e migração"
# De: Ideias → Para: Spec
# Usuário: Ryan Costa
# ✅ Transição permitida e registrada
# Histórico: 2026-12-14T16:40:00-03:00 | Ryan Costa | Ideias → Spec

# Tentativa inválida
trama quadro --id T-003-1 --de Feito --para Fazendo --usuario "Ryan Costa"

# Saída esperada:
# ❌ Movimento de Cartão Recusado
# Cartão: T-003-1
# De: Feito → Para: Fazendo
# Motivo: Cartão em coluna "Feito" não pode ser movido para "Fazendo" (já concluído).
# Transições permitidas: None
```

## Dependências
- `tools/trama/src/trama/contracts/board.py` (modelos `Board` + `Card` — T-06).
- Templates de board/quadro (conceitoual, ainda não criado em T-07, mas a lógica espera configuração JSON).
- JSON ou YAML com configuração do quadro: `{ "colunas": ["Ideias", "Spec", "Plano", "Aprovado", "Fazendo", "Revisão", "Feito"], "transicoes_permitidas": [["Ideias", "Spec"], ["Spec", "Plano"], ...] }`.

## fluxo de Transições Permitidas (Exemplo)

| De \ Para | Ideias | Spec | Plano | Aprovado | Fazendo | Revisão | Feito |
|---|---|---|---|---|---|---|---|
| **Ideias** | — | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Spec** | ❌ | — | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Plano** | ❌ | ❌ | — | ✅ | ✅ | ❌ | ❌ |
| **Aprovado** | ❌ | ❌ | ❌ | — | ✅ | ❌ | ❌ |
| **Fazendo** | ❌ | ❌ | ❌ | ❌ | — | ✅ | ❌ |
| **Revisão** | ❌ | ❌ | ❌ | ❌ | ❌ | — | ❌ |
| **Feito** | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | — |

*(✅ = permitido, ❌ = proibido, — = está na coluna)*

## Notas
- No ambiente Windows nativo, execução via `uv run --project tools/trama` (sandbox desabilitado).
- O skill deve ser executado a partir da raiz do repositório `trama`.
- A configuração de transições permitidas pode ser estática (definida no skill) ou dinâmica (lida de `docs/board.json`).
- O histórico de transições pode ser persistido em `docs/board_history/` como arquivos JSON timestampados.
- Este skill integra-se com `trama-plano` (T-11) para mover tarefas entre estágios de implementação.

## Próximos Passos (Pós-T-13)
- Não há próximos passos imediatos; T-13 encerra a sequência de skills principais (T-06 a T-13).
- Skills futuras poderiam estender: `trama-board-export`, `trama-board-import`, `trama-board-analytics` (métricas de throughput, lead time, etc.).
