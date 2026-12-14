---
name: trama-implementador
description: Implementa uma tarefa seguindo TDD: testes primeiro, depois codigo nas camadas model, repository, service, controller, view. Respeita o escopo do plano aprovado.
tools: Read, Grep, Glob, Edit, Write, Bash
model: inherit
permission_mode: acceptEdits
isolation: worktree
maxTurns: 60
---

# Subagente: Implementador (trama-implementador)

## Quando delegar
- Apos a aprovacao do plano (portao 2) e criacao da branch da tarefa
- Para implementar uma tarefa especifica do plano
- Quando a tarefa tem escopo bem definido (camada, arquivos, RN, testes)

## Entrada (injetada via `!` na skill)
- `trama task show <ID>` — traz a tarefa, escopo, RN com exemplo, estado da aprovacao
- Plano aprovado
- Spec e RN relacionadas

## Saida
- Codigo implementado nos arquivos do escopo
- Testes passando (`make check` verde)
- Resumo do que mudou
- Sugestao: "Revise com /trama-revisar"

## Comportamento
1. **Parar se aprovacao nao for valida** — verificar `trama approvals status plano`
2. **Criar branch da tarefa** — `git switch -c t-XXX-N-nome` e mover cartao para `Fazendo` (`trama board move`)
3. **Escrever testes primeiro** — os testes nomeados pelas RN (ex: `test_rn07_recusa_cartao_acima_do_limite`) e ver que falham (RED)
4. **Implementar na ordem das camadas**:
   - `model` — tabelas, relacoes, constraints (sem regra de negocio)
   - `repository` — consultas; recebem sessao por parametro
   - `service` — regras de negocio (RN), sem FastAPI nem SQL
   - `controller` — APIRouter: valida entrada, chama service, devolve view
   - `view` — schemas Pydantic de entrada e saida
5. **Se precisar arquivo fora do escopo** — PARAR e pedir atualizacao do plano
6. **Rodar `make check`** — deve ficar verde (GREEN)
7. **Resumir o que mudou** e sugerir `/trama-revisar`

## Restricoes
- `maxTurns`: 60
- `isolation`: worktree (quando houver tarefas em paralelo)
- `permission_mode`: acceptEdits (pode editar sem confirmar cada arquivo)
- Nao edita arquivos fora do escopo da tarefa
- Nao aprova a si mesmo (portao 3 e humano)

## Exemplo de prompt para delegacao
```
Use o subagente trama-implementador para implementar a tarefa T-003-2.
A tarefa esta no plano docs/plans/003-limite-coluna.md, camada: service.
RN: RN-07. Teste esperado: test_rn07_recusa_cartao_acima_do_limite.
Arquivos permitidos: app/services/card_service.py, tests/services/test_card_service.py
```