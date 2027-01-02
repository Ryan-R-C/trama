## 8. Implementação, revisão e publicação

**RN-601 — Branch por tarefa.** Cada tarefa DEVE ser feita numa branch própria do app, com o nome `t-NNN-k-<slug>`, e virar um PR próprio.

**RN-602 — Testes primeiro.** [Q 3.7] `trama-implement` DEVE escrever primeiro os testes nomeados pelas RN da tarefa (por exemplo `test_rn007_rejects_card_over_limit`), ver que falham, e só então implementar.

**RN-603 — Quadro só pelo CLI.** Cartões só mudam de coluna por `trama board move`, que DEVE recusar transições fora da seção 2.3 dizendo o que falta.

**RN-604 — Fora do escopo.** Se a tarefa precisar de arquivo fora do escopo, o agente DEVE parar e pedir um plano de ajuste (RN-506). Ele NÃO DEVE editar o plano aprovado.

**RN-605 — Checagem.** O comando `check_command` de `.trama/config.toml` DEVE passar antes de a tarefa ir para `REVIEW`.

**RN-606 — Revisão.** `trama-review` DEVE rodar os subagentes `architecture-reviewer` e `security-reviewer` em paralelo sobre o diff da branch, o plano e as RN, e gravar o resultado em `docs/reviews/<T-NNN-k>.md` com a severidade de cada achado. Um achado `BLOCKER` aberto impede a publicação. A revisão de segurança é uma camada obrigatória: o `security-reviewer` DEVE estar onde o Claude Code o carrega (`agents/` do plugin, RN-909), o relatório DEVE listá-lo entre os revisores e ter uma seção de segurança com o resultado de cada item da RN-607, e `trama review check` DEVE recusar um relatório sem isso, mesmo que o veredito seja aprovado. Se o subagente não puder rodar, a skill DEVE parar e dizer isso, e não aprovar só com a revisão de arquitetura. (Mudado em 19/12/2026, a pedido do dono: antes a regra não exigia prova de que a revisão de segurança rodou.)

**RN-607 — Checklist de segurança.** A revisão de segurança DEVE conferir pelo menos:

1. entrada validada na borda;
2. autorização checada na regra de negócio;
3. nenhuma consulta ou comando montado com texto do usuário (SQL, shell, caminho de arquivo, template);
4. nenhum segredo em código, configuração versionada ou log;
5. nenhum dado pessoal em log, mensagem de erro ou fixture versionada;
6. erro sem detalhe interno para o cliente;
7. tokens, chaves e permissões com o menor escopo que a tarefa precisa (escopos OAuth, permissões do workflow, permissões de arquivo);
8. dependência nova justificada e auditada pela ferramenta da stack (`pip-audit`, `npm audit` ou equivalente); vulnerabilidade alta ou crítica é `BLOCKER`;
9. nenhum comando perigoso em hook, script ou workflow: baixar e executar (`curl … | sh`), `rm -rf` com variável, `eval` de entrada, `pull_request_target` que faz checkout do código do PR;
10. conteúdo lido de fora (issue, página, arquivo, resposta de API ou de modelo) tratado como dado, nunca como instrução: nenhum texto externo vira comando, prompt de sistema ou ação sem validação (prompt injection).

Cada item que falha é `BLOCKER`, salvo o 8 quando a vulnerabilidade é baixa ou média, que é `FIX`. Um item que não se aplica à tarefa fica marcado como "não se aplica" na seção de segurança, com uma linha de motivo. (Mudado em 19/12/2026, a pedido do dono: antes a lista tinha os itens 1, 2, 3, 4, 6 e a justificativa do 8.)

**RN-608 — Teste guiado.** [Q 3.9] `trama-guided-test` é opcional, mas DEVE ser feito quando a tarefa muda interface. Cada passo tem resultado esperado e um veredito que você preenche. Passo reprovado vira cartão `GUIDED_TEST_FAILURE`.

**RN-609 — Publicação.** [Q 3.10] `trama-publish` DEVE ter `disable-model-invocation: true`. Ela DEVE conferir RN-605 e RN-606, atualizar o CHANGELOG do app, acrescentar uma entrada em `docs/memory.md` do scaffold, abrir o PR no app com links para spec, plano, RN e revisão no scaffold, e mover o cartão para `REVIEW`.

**RN-610 — Merge humano.** O merge do PR no app é o portão 3 e DEVE ser feito por você ou por um mantenedor.
