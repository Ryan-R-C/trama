## 6. Plano

**RN-401 — Pré-condição.** `trama-plan` NÃO DEVE criar plano sem aprovação `SPEC` válida.

**RN-402 — Tamanho da tarefa.** [Q 3.5] Cada tarefa DEVE tocar uma camada e até `MAX_FILES_PER_TASK` arquivos, testes incluídos.

**RN-403 — RN e testes por tarefa.** Cada tarefa DEVE citar as RN do projeto que implementa e nomear um teste para cada uma.

**RN-404 — Ordem.** [Q 3.6] As tarefas DEVEM vir ordenadas por prioridade e, dentro da mesma prioridade, por dependência entre camadas.

**RN-405 — Desafio de prioridade.** Para cada objetivo `HIGH`, o plano DEVE trazer uma linha que justifique a prioridade. Se o objetivo parecer secundário, a skill DEVE dizer por quê e perguntar antes de seguir (ou, sem humano, registrar como `DEFAULT`).

**RN-406 — Escopo da tarefa.** O campo `files` DEVE listar exatamente os caminhos que a tarefa pode editar no app, relativos a `app/`. Ele é o escopo que os hooks e as guardas aplicam (RN-702, RN-708).

**RN-407 — Plano válido.** O plano DEVE passar em `trama validate` antes de pedir aprovação.

**RN-408 — Cartões.** Ao criar um plano, o CLI DEVE criar um cartão por tarefa na coluna `PLAN`.
