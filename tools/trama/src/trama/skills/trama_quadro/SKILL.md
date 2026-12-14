---
name: trama-quadro
description: Mostra o quadro Kanban e move cartões somente pelo CLI, que aplica a tabela de transições. Um cartão por tarefa ao montar o plano. Use quando alguém pedir para ver o quadro, criar cartões de um plano ou mover um cartão.
argument-hint: "[comando]"
allowed-tools: Read Grep Glob Bash(uv run trama *)
---

Estado atual do quadro:

!`uv run trama board show`

1. Crie um cartão por tarefa ao montar o plano (`trama plan new` + `trama board add`).
2. Mova cartões **somente** com `uv run trama board move <cartao> <coluna>` — nunca edite `.trama/board.json` à mão (o hook T-17 bloqueia).
3. Transição fora da tabela é recusada nomeando a exigência que falta: Ideias→Spec (briefing), Spec→Plano (aprovação válida da spec), Plano→Aprovado (aprovação válida do plano), Aprovado→Fazendo (branch com o ID), Fazendo→Revisão (`make check` verde + PR aberto), Revisão→Feito (PR mesclado).
4. Mova um passo por vez, para a frente.
