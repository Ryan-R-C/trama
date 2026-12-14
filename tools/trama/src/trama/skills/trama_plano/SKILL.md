---
name: trama-plano
description: Transforma a especificação aprovada em um plano de tarefas pequenas, cada uma com camada MVC, arquivos permitidos, critérios de aceite e testes que citam as RN. Use quando a spec tiver aprovação válida e alguém pedir para planejar ou quebrar o trabalho em tarefas.
argument-hint: "[título do plano]"
allowed-tools: Read Grep Glob Bash(uv run trama *)
---

Estado atual da spec:

!`uv run trama approvals status spec`

1. Se o estado acima não for "válida", pare e diga qual documento precisa de aprovação.
2. Leia docs/spec/, docs/adr/ e o AGENTS.md. Use o subagente explorador para mapear o código existente.
3. Crie o arquivo com `uv run trama plan new "$ARGUMENTS"` e preencha pelo template.
4. Quebre em tarefas que caibam em uma sessão: uma camada por tarefa (model, repository, service, controller, view), até 5 arquivos, testes inclusos.
5. Cada tarefa cita as RN que implementa e nomeia o teste de cada RN.
6. Ordene por prioridade e dependência: objetivos de prioridade alta primeiro; dentro deles, models antes de services e services antes de controllers. Se algo marcado como alta parecer secundário, diga por quê em uma linha e pergunte antes de seguir.
7. Liste riscos e o que fica para depois.
8. Rode `uv run trama validate` no plano e corrija até passar.
9. Termine com um resumo de 5 linhas e peça: "Revise o plano e aprove com /trama-aprovar plano <caminho>".
