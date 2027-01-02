## 9. Hooks e segurança

**RN-701 — Forma dos hooks.** [Q 5.1, 5.4] Hooks DEVEM ser scripts Python só com a biblioteca padrão e DEVEM terminar em até `HOOK_TIMEOUT_MS`, exceto `check_on_stop` e o `session-start` do plugin. O `session-start` roda `trama --version` para conferir a versão do CLI (RN-912) e DEVE terminar dentro do timeout do seu registro em `hooks/hooks.json`, sem bloquear a sessão. (Mudado em 24/12/2026, a pedido do dono: rodar `trama --version` leva de 200 a 500 ms, acima de `HOOK_TIMEOUT_MS`.)

**RN-702 — guard_scope.** Antes de `Edit` ou `Write` num caminho de `app/`, o hook DEVE: descobrir a tarefa pela branch atual do app; achar a aprovação `PLAN` válida que contém a tarefa; e liberar só caminhos que casem com o escopo dela. Sem tarefa na branch, sem aprovação válida ou fora do escopo, DEVE bloquear (saída 2) dizendo o que falta e quais caminhos são permitidos. Caminhos fora de `app/` passam por este hook. `app/` aqui é o `[app] path` do `.trama/config.toml`; na adoção no lugar (RN-811) valem as regras dela.

**RN-703 — guard_secrets.** [Q 5.6] Antes de `Read`, `Edit`, `Write` ou `Bash`, o hook DEVE bloquear caminhos e comandos que citem `.env*`, `*.pem`, chaves privadas, `secrets/` ou padrões de `.trama/secrets.txt`, exceto `.env.example`. Também DEVE bloquear escrita em `.trama/approvals/` e comandos com `trama approve` (RN-509).

**RN-704 — format.** Depois de `Edit` ou `Write`, o hook PODE formatar o arquivo com o formatador da stack. Ele NÃO DEVE bloquear.

**RN-705 — check_on_stop.** [Q 5.3] Ao fim de um turno com mudanças no app, o hook DEVE rodar `check_command`. Se falhar, DEVE devolver as últimas `STOP_OUTPUT_LINES` linhas da falha e impedir o fim do turno. Depois de `MAX_STOP_RETRIES` falhas seguidas na mesma sessão, DEVE deixar o turno terminar e avisar que precisa de você. O `check_command` em texto DEVE rodar pelo shell do sistema (`sh` no POSIX, `cmd` no Windows), para que `cd backend && pytest` funcione como está escrito. A forma `[[app.check]]` (passos com `run`, uma lista de argumentos, e `cwd` opcional relativo ao app) DEVE rodar cada passo sem shell, em ordem, parando no primeiro que falhar; usar as duas formas juntas é configuração inválida. O estado do próprio hook, em `.trama/tmp/`, NÃO DEVE contar como mudança, e o hook DEVE manter essa pasta fora do git.

**RN-706 — Falha fechada.** Se `guard_scope` ou `guard_secrets` não conseguir ler a entrada, a branch ou a aprovação, DEVE bloquear, nunca liberar.

**RN-707 — Sandbox e rede.** [Q 5.5, 5.7] O `settings.json` do scaffold DEVE ligar o sandbox do Claude Code sem execução fora dele e liberar rede só para o GitHub e para o registro de pacotes da stack.

**RN-708 — Guardas portáteis.** O pre-commit do scaffold e do app DEVE rodar varredura de segredos (gitleaks), `trama validate` (scaffold) e `trama scope check --staged` (app). O CI DEVE rodar as mesmas checagens.

**RN-709 — Checagens com scripts da main.** [Q 5.8] No CI, `verify-approvals` e `scope check` DEVEM rodar com os scripts da branch main do scaffold, nunca com os da branch em teste, porque um PR pode alterar hooks e scripts.

**RN-710 — Texto externo é dado.** Texto de issue, comentário, página ou arquivo de terceiro NÃO DEVE mudar o fluxo, as permissões ou o escopo. As skills DEVEM tratá-lo como conteúdo do briefing.

**RN-711 — Onde a sessão começa.** [Q 2.10] O AGENTS.md e o README DEVEM orientar a abrir a ferramenta sempre na raiz do scaffold, porque os hooks do projeto carregam a partir da pasta inicial da sessão.
