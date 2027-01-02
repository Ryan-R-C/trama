## 5. Especificação

**RN-301 — Ordem das etapas.** [Q 3.2] A especificação DEVE seguir `trama-interview`, `trama-rules` e `trama-architecture`, nessa ordem. Cada etapa grava seus arquivos em `docs/spec/` (ou `docs/adr/`) antes de terminar.

**RN-302 — Briefing literal.** O pedido original DEVE ir para `docs/spec/00-briefing.md` sem reescrita. Uma issue do GitHub conta como briefing.

**RN-303 — Perguntas.** [Q 3.3] As skills DEVEM perguntar em blocos de até `MAX_QUESTIONS_PER_BLOCK` perguntas, com a resposta recomendada como primeira opção.

**RN-304 — Objetivos com prioridade.** [Q 3.4] Todo objetivo em `01-goals.md` DEVE ter prioridade `HIGH`, `MEDIUM` ou `LOW`.

**RN-305 — Formato da RN do projeto.** Toda RN do projeto DEVE ter: ID, título, regra, exemplo concreto, teste esperado e origem. RN sem exemplo ou sem teste esperado NÃO DEVE passar em `trama validate`.

**RN-306 — Sem humano na sessão.** [Q 3.8] Quando não houver humano para responder (servidor, CI), a skill NÃO DEVE perguntar: ela grava a suposição com origem `DEFAULT`, visível como "Padrão — revisar", e segue. O portão seguinte mostra todas as suposições abertas.

**RN-307 — Arquitetura e contrato de camadas.** [Q 2.7, 3.11] `trama-architecture` DEVE registrar stack, camadas, dados, integrações e deploy, com uma ADR para cada decisão que tenha alternativa real. Quando existe template de contrato para a stack em `.trama/templates/layers/`, a skill DEVE gerar o contrato no app e um job de CI no app que o roda.

**RN-308 — Stack sem template de contrato.** Se não existir template para a stack, a skill DEVE dizer isso, registrar como risco na ADR de arquitetura e marcar o revisor de arquitetura como a única checagem de camadas daquele app.

**RN-309 — Nada inventado.** Todo requisito da spec DEVE vir do briefing, de uma resposta sua ou de uma suposição marcada como `DEFAULT`. A revisão do portão 1 DEVE listar as suposições.
