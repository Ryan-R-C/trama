## 10. Projeto existente

**RN-801 — Adoção.** [Q 7.2] `trama adopt <repositório>` DEVE criar um scaffold novo e público a partir do base (`<nome>-trama`) e colocar o repositório existente em `app/`, por clone ou pelo caminho local, sem mudar o histórico dele.

**RN-802 — Mínimo no app.** [Q 7.3] A adoção NÃO DEVE mudar código do app. Ela DEVE abrir no app um único PR, que só acrescenta o job de CI da Trama em modo `WARN`. `--dry-run` DEVE mostrar tudo antes de fazer.

**RN-803 — Comando de checagem.** A adoção DEVE detectar o comando de checagem do app pela stack (pyproject, package.json, pom.xml e outros) e gravá-lo em `check_command`. Se não detectar, DEVE perguntar. Se o app não tiver testes, DEVE registrar isso no mapa e criar um cartão `DEBT`.

**RN-804 — Mapa sem editar.** `trama-adopt` DEVE gravar `docs/spec/00-current-state.md` com stack, comandos, pastas, camadas, testes existentes e trechos sem teste, sem editar nada no app.

**RN-805 — Comandos verificados.** Todo comando citado no mapa ou no AGENTS.md DEVE ter sido rodado; o mapa registra se funcionou. Comando quebrado vira cartão `DEBT`.

**RN-806 — Regras que já existem.** [Q 7.4] As regras que o código já aplica DEVEM virar RN do projeto com origem `arquivo:linha` e marca `DEFAULT`.

**RN-807 — Camadas no legado.** [Q 7.5] O contrato de camadas DEVE valer para código novo. Cada desvio do código atual vira um cartão `DEBT`, e o contrato registra as exceções existentes até elas serem corrigidas.

**RN-808 — Portão 1 do estado atual.** Nenhuma tarefa PODE começar antes da aprovação `SPEC` do mapa e das RN extraídas.

**RN-809 — Testes de caracterização.** [Q 7.7] Antes da primeira tarefa que mexer num módulo sem teste, o agente DEVE escrever testes que travem o comportamento atual daquele módulo.

**RN-810 — Aviso vira bloqueio.** [Q 7.6] O job de CI da Trama no app passa de `WARN` para `BLOCK` quando `trama ci promote` for rodado depois de `CI_WARN_DAYS` dias sem falso positivo registrado.

**RN-811 — Adoção no lugar.** Um projeto PODE adotar a Trama no próprio repositório, sem scaffold, com `[app] path = "."`. Nesse modo o app é o repositório: o código é o que casar com `[app] code_paths` (todos os arquivos, se a lista estiver vazia), a branch é a do próprio repositório e `check_command` roda na raiz. O guard_scope (RN-702) DEVE agir só numa branch de tarefa (`t-NNN-k-...`) e só sobre o código; em outra branch vale o fluxo do próprio projeto e o hook deixa passar. Uma pasta chamada `app/` nesse modo é só uma pasta do projeto.

**RN-812 — Índice de regras na adoção no lugar.** Na adoção no lugar, `docs/spec/02-rules.md` PODE ser um índice: uma tabela em que cada linha cita uma fonte de regras entre crases (um arquivo, `AGENTS.md`, ou uma seção dele, `AGENTS.md#Regras`) e o SHA-256 dela. O hash de um arquivo inteiro é o dos seus bytes (o mesmo do `sha256sum`); o de uma seção é o do seu texto normalizado pela RN-203, do título até o próximo título de nível igual ou maior, fora de blocos de código. `trama spec check` DEVE falhar quando uma fonte mudou e o índice ainda tem o hash antigo, quando a fonte não existe ou quando o título não aparece exatamente uma vez. `trama spec sync` DEVE gravar os hashes atuais e nada gravar se alguma fonte tiver problema. Mudar o índice invalida a aprovação da spec, como manda a RN-505.

**RN-813 — trama doctor.** `trama doctor` DEVE só ler, sem rede, e apontar o que o projeto precisa para a Trama funcionar: config legível; forma do check (`check_command` ou `[[app.check]]`, não as duas; passo cujo programa não está no PATH é aviso); modo de adoção (no lugar sem `code_paths` é aviso); plugin declarado no `.claude/settings.json` e a `ref` dele igual a `trama-agent-v<versão do CLI>` (diferente é aviso); hook do próprio projeto no mesmo evento de um guarda do plugin (aviso); índice de regras desatualizado (RN-812, falha). Com alguma falha, DEVE sair com código 1. DEFAULT (a revisar): esta é a primeira lista da decisão 12.
