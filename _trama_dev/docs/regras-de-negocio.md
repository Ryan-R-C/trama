# Regras de negócio — Trama (repositório base de skills e agentes)

Versão 1.0 · 10/12/2026 · Origem: [plano do projeto](https://claude.ai/artifact/FDHULDGFc7ghjAdbyLFSfy) (11 decisões bloqueantes na aba "Visão geral" e aba "Questões detalhadas", fechadas em 10/12/2026).

Este arquivo é a especificação do comportamento da Trama. Cada regra tem um ID estável (`RN-xxx`), e o código, os testes, as skills e os hooks que a implementam citam esse ID. Mudar uma regra é uma decisão de produto: primeiro se atualiza este arquivo, depois o código.

- **DEVE** = obrigatório · **NÃO DEVE** = proibido · **PODE** = opcional.
- Valores em `MAIUSCULAS` são parâmetros configuráveis (seção 13) e nunca ficam fixos no código.
- `[Q 3.5]` aponta a questão de origem na aba "Questões detalhadas". Questões marcadas lá como "Padrão — revisar" estão valendo, mas são as primeiras candidatas a mudar.
- Nomes de campos, enums, comandos e skills ficam em inglês, porque o produto e o código são em inglês [Q 1.7]. O texto das regras fica em português [Q 1.8].

## 1. Glossário

| Termo | Definição |
|---|---|
| Repositório base | O repositório `trama`, marcado como template no GitHub. Tem skills, subagentes, hooks, templates de texto e o CLI. Não tem código de aplicação (RN-103). |
| Scaffold | Cópia do repositório base feita para um produto. Guarda o processo: specs, planos, ADRs, aprovações, quadro, revisões e memória. |
| App | Repositório do código do produto. Fica na pasta `app/` do scaffold, com git próprio (RN-102). |
| Começo | Forma de iniciar um produto: `NEW_PRODUCT` (produto novo) ou `ADOPTION` (projeto existente sem IA). |
| Skill | Pasta com um `SKILL.md` no padrão Agent Skills. Diz o que fazer numa etapa. |
| Subagente | Agente com contexto, ferramentas e modelo próprios, definido em `.claude/agents/`. Diz quem faz. |
| Hook | Script que o Claude Code roda em pontos do ciclo da sessão. Garante o que não pode depender do modelo. |
| Guarda portátil | Checagem que repete a regra de um hook fora do Claude Code: no pre-commit do git e no CI. |
| Portão | Ponto em que o fluxo só segue com aprovação humana: spec, plano e PR. |
| Aprovação | Arquivo em `.trama/approvals/` que registra quem aprovou qual documento, quando e com qual hash. |
| Spec | Conjunto de `docs/spec/`: briefing, objetivos, regras de negócio do projeto e fora de escopo. |
| RN do projeto | Regra de negócio do produto que a Trama ajuda a construir, numerada dentro de cada scaffold. Não confundir com as RN deste arquivo. |
| Plano | Arquivo `docs/plans/NNN-slug.md` com as tarefas de uma entrega. |
| Tarefa | Unidade de trabalho de uma sessão: uma camada, uma branch, um PR. ID `T-NNN-k`. |
| Escopo | Lista de caminhos (globs) que uma tarefa pode editar no app. |
| Cartão | Item do quadro que representa uma tarefa. |
| Quadro | Arquivo `.trama/board.json` com colunas e cartões. |
| Contrato de camadas | Regra de dependência entre camadas do app (import-linter, dependency-cruiser) gerada pela skill de arquitetura e checada no CI do app. |
| Suposição | Resposta que a skill escolheu sem humano na sessão. Fica marcada como `DEFAULT` ("Padrão — revisar"). |

## 2. Tipos e estados

### 2.1 Tipo de aprovação

| Valor | Documento aprovado | Portão |
|---|---|---|
| `SPEC` | Arquivos de `docs/spec/` (hash do conjunto) | 1 |
| `PLAN` | Um arquivo de `docs/plans/` | 2 |
| `PR` | Um PR do app (hash do commit de cabeça) | 3 |

### 2.2 Origem da aprovação

| Valor | Quando |
|---|---|
| `LOCAL` | Você aprovou na sua máquina, pelo CLI, no seu próprio terminal (RN-503, RN-504). (Mudado em 19/12/2026: antes dizia "pela skill `trama-approve` ou pelo CLI".) |
| `GITHUB_LABEL` | Um mantenedor pôs o rótulo `trama:approved` no GitHub (RN-508). |
| `RUNNER` | Você aprovou pelo painel do runner próprio (fase 3). |

### 2.3 Colunas do quadro e transições

| De | Para | Exige |
|---|---|---|
| `IDEAS` | `SPEC` | `docs/spec/00-briefing.md` existe |
| `SPEC` | `PLAN` | Aprovação `SPEC` válida |
| `PLAN` | `APPROVED` | Aprovação `PLAN` válida do plano da tarefa |
| `APPROVED` | `DOING` | Branch da tarefa existe no app |
| `DOING` | `REVIEW` | Checagem do app verde e PR aberto |
| `REVIEW` | `DONE` | PR mesclado |
| `REVIEW` | `DOING` | Revisão com achado `BLOCKER` ou PR com pedido de mudança |

O rótulo de cada coluna aparece no idioma `DOCS_LANGUAGE` (em pt-BR: Ideias, Spec, Plano, Aprovado, Fazendo, Revisão, Feito) [Q 6.2]. Nenhuma outra transição existe (RN-603).

### 2.4 Prioridade de objetivo

`HIGH`, `MEDIUM`, `LOW` [Q 3.4].

### 2.5 Severidade de achado de revisão

| Valor | Significa | Efeito |
|---|---|---|
| `BLOCKER` | Viola RN do projeto, contrato de camadas ou segurança | Impede a publicação (RN-606) |
| `FIX` | Bug provável ou teste faltando | Deve ser corrigido ou justificado no PR |
| `SUGGESTION` | Melhoria | Não impede nada |

### 2.6 Camada

O contrato de camadas de cada app define as camadas. Quando a stack segue MVC, os valores padrão são `CONTROLLER`, `SERVICE`, `REPOSITORY`, `MODEL` e `VIEW`, com dependência só nesse sentido e `VIEW` usada só por `CONTROLLER` (RN-307).

### 2.7 Origem de uma resposta na spec

`USER` (você respondeu) ou `DEFAULT` (suposição da skill, exibida como "Padrão — revisar") (RN-306).

## 3. Escopo

**RN-101 — Dois começos.** [Q 1.5] A Trama DEVE suportar dois começos: `NEW_PRODUCT`, a partir do template, e `ADOPTION`, para um projeto existente que ainda não usa IA. Depois da preparação, o fluxo é o mesmo nos dois.

**RN-102 — Dois repositórios públicos.** [Q 2.1, 2.2, 2.3] Todo produto DEVE ter dois repositórios públicos: o scaffold e o app. O app DEVE ficar na pasta `app/` do scaffold, com git próprio, e `app/` DEVE estar no `.gitignore` do scaffold. O scaffold NÃO DEVE conter código do app, e o app NÃO DEVE conter specs, planos ou aprovações; ele leva só um `AGENTS.md` curto que aponta para o scaffold [Q 2.4, 2.5].

**RN-103 — Sem código de aplicação no base.** [Q 2.7] O repositório base NÃO DEVE conter código de aplicação, preset ou esqueleto de stack. Ele contém skills, subagentes, hooks, templates de texto (inclusive de contratos de camadas) e o CLI. A stack de cada produto é escolhida na skill de arquitetura (RN-307).

**RN-104 — Ferramentas por fase.** [Q 8.1, 8.2, 8.3] Na fase 1 a Trama DEVE funcionar no Claude Code. Na fase 2 DEVE funcionar também no Codex e no GitHub Copilot. Cursor e Gemini CLI ficam para depois da 1.0.

**RN-105 — Idiomas.** [Q 1.7, 1.8, 1.9] Skills, CLI, código, README e AGENTS.md DEVEM estar em inglês. Os documentos que as skills geram num projeto (spec, planos, ADRs, revisões) DEVEM usar o idioma `DOCS_LANGUAGE` do scaffold.

**RN-106 — Licença e crédito.** [Q 1.6, 1.10] O repositório base DEVE ter licença MIT. O README DEVE citar o Urdume e o Curso em Vídeo como inspiração. Nenhum texto, skill ou arquivo do Urdume PODE ser copiado.

**RN-107 — Fora da 1.0.** [Q 1.11] Ficam fora da versão 1.0: presets de código, Cursor e Gemini CLI, aprovação dupla, sincronização com GitHub Projects e etapa de design com Stitch e Nano Banana. O plugin do Claude Code saiu desta lista por decisão do dono em 18/12/2026 e entra na 1.0 (RN-909 a RN-912; plano em `_trama_dev/docs/plano-plugin.md`).

## 4. Contratos de arquivo

**RN-201 — Arquivos são a memória do fluxo.** Skills, hooks, CLI e runner NÃO DEVEM depender do histórico de uma conversa. Tudo o que uma etapa passa para outra DEVE estar num arquivo do scaffold.

**RN-202 — Validação.** Todo arquivo de contrato DEVE passar em `trama validate`. O pre-commit do scaffold DEVE rodar essa validação.

**RN-203 — Normalização para hash.** O hash é SHA-256 do conteúdo em UTF-8, com fim de linha LF, sem espaços no fim das linhas e com exatamente uma quebra de linha no fim do arquivo. Para `SPEC`, o hash é do conjunto dos arquivos de `docs/spec/` em ordem alfabética, cada um precedido do seu caminho.

**RN-204 — IDs.** Plano: `NNN`, três dígitos, sequencial no scaffold. Tarefa: `T-NNN-k`. RN do projeto: `RN-NNN`, sequencial no scaffold. ADR: `NNNN`. Branch da tarefa no app: `t-NNN-k-<slug>`.

**RN-205 — Nomes fixos de arquivo.** Os nomes dos arquivos gerados são fixos e em inglês, para o código achá-los; o conteúdo segue `DOCS_LANGUAGE`. Spec: `docs/spec/00-briefing.md`, `01-goals.md`, `02-rules.md`, `03-out-of-scope.md` e, na adoção, `00-current-state.md`. Revisões: `docs/reviews/<T-NNN-k>.md`. Testes guiados: `docs/guided-tests/<T-NNN-k>.md`. Memória: `docs/memory.md`.

**RN-206 — Documentação da própria Trama.** No repositório base, as regras, o roadmap e as instruções de desenvolvimento da Trama ficam em `_trama_dev/`, porque `docs/`, `AGENTS.md` e `CLAUDE.md` da raiz são copiados para todo scaffold e falam com quem usa a Trama.

Contratos mínimos (os modelos pydantic em `tools/trama/` são a fonte da verdade; os JSON Schemas são gerados deles):

```text
Approval  (.trama/approvals/<kind>-<id>-<aaaammddThhmmss>.json)
  version: 1
  kind: SPEC | PLAN | PR
  document: str            # caminho relativo ao scaffold, ou "app#<número do PR>"
  sha256: str
  approved_by: str         # "Nome <email>" do git config, ou login do GitHub
  approved_at: datetime    # com fuso
  source: LOCAL | GITHUB_LABEL | RUNNER
  event_id: str | null     # id do evento de rótulo, obrigatório quando source = GITHUB_LABEL
  scope: {task_id: [glob]} | null   # só em PLAN (RN-510)
  notes: str | null

Board  (.trama/board.json)
  version: 1
  cards: [Card]
Card
  id: str                  # T-NNN-k
  title: str
  column: IDEAS | SPEC | PLAN | APPROVED | DOING | REVIEW | DONE
  plan: str | null
  rules: [str]             # RN do projeto
  branch: str | null
  pr: str | null
  kind: TASK | DEBT | GUIDED_TEST_FAILURE
  updated_at: datetime

Plan  (docs/plans/NNN-slug.md, frontmatter YAML + corpo de até uma página)
  id: str
  title: str
  spec_sha256: str
  rules: [str]
  tasks: [Task]
  risks: [str]
Task
  id: str                  # T-NNN-k
  title: str
  layer: str               # camada do contrato do app
  priority: HIGH | MEDIUM | LOW
  files: [glob]            # relativos a app/
  acceptance: [str]
  tests: [str]             # um nome de teste por RN citada

Config  (.trama/config.toml)
  [trama]   version, mode = NEW_PRODUCT | ADOPTION, docs_language
  [app]     path = "app", check_command | [[app.check]] {run = [str], cwd}, code_paths = [glob]
  [layers]  contract = caminho do contrato no app, order = [str]
  [tools]   enabled = ["claude-code", ...]
  [ci]      mode = WARN | BLOCK, warn_since = data
  [params]  valores da seção 13 que o projeto mudou
```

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

## 6. Plano

**RN-401 — Pré-condição.** `trama-plan` NÃO DEVE criar plano sem aprovação `SPEC` válida.

**RN-402 — Tamanho da tarefa.** [Q 3.5] Cada tarefa DEVE tocar uma camada e até `MAX_FILES_PER_TASK` arquivos, testes incluídos.

**RN-403 — RN e testes por tarefa.** Cada tarefa DEVE citar as RN do projeto que implementa e nomear um teste para cada uma.

**RN-404 — Ordem.** [Q 3.6] As tarefas DEVEM vir ordenadas por prioridade e, dentro da mesma prioridade, por dependência entre camadas.

**RN-405 — Desafio de prioridade.** Para cada objetivo `HIGH`, o plano DEVE trazer uma linha que justifique a prioridade. Se o objetivo parecer secundário, a skill DEVE dizer por quê e perguntar antes de seguir (ou, sem humano, registrar como `DEFAULT`).

**RN-406 — Escopo da tarefa.** O campo `files` DEVE listar exatamente os caminhos que a tarefa pode editar no app, relativos a `app/`. Ele é o escopo que os hooks e as guardas aplicam (RN-702, RN-708).

**RN-407 — Plano válido.** O plano DEVE passar em `trama validate` antes de pedir aprovação.

**RN-408 — Cartões.** Ao criar um plano, o CLI DEVE criar um cartão por tarefa na coluna `PLAN`.

## 7. Aprovação

**RN-501 — Três portões.** [Q 4.1] Spec, plano e PR DEVEM ter aprovação humana antes de o fluxo seguir.

**RN-502 — Quem aprova.** [Q 4.2] Só o dono do projeto aprova localmente. No GitHub, só quem tem papel de mantenedor ou admin no scaffold.

**RN-503 — Skill de aprovação.** [Q 4.3] A skill de aprovação (`trama-approve`, no plugin `approve`) DEVE manter `disable-model-invocation: true` e NÃO DEVE rodar `trama approve`, nem por injeção de contexto (`!`) nem por `allowed-tools`: as permissões da sessão o negam (RN-509). Ela DEVE mostrar ao humano o comando exato para rodar no próprio terminal (`uv run --project tools/trama trama approve <spec|plan|pr> <caminho>` dentro de um scaffold; `trama approve …` onde o CLI está instalado, RN-912) e o estado atual da aprovação. O modelo continua sem nunca escrever o arquivo de aprovação. (Mudado em 19/12/2026: antes a skill DEVIA rodar `trama approve` por injeção de contexto, o que o `.claude/settings.json` do template bloqueia.)

**RN-504 — CLI de aprovação.** `trama approve <kind> <documento>` DEVE gravar um arquivo novo (nunca sobrescrever um antigo), com `approved_by` tirado do `git config` e `source = LOCAL`. O comando PODE ser rodado direto no seu terminal.

**RN-505 — Invalidação.** [Q 4.5] Uma aprovação vale enquanto o hash do documento atual for igual ao `sha256` gravado. Vale a aprovação mais recente com hash igual.

**RN-506 — Sem aprovação parcial.** [Q 4.6] Um plano é aprovado inteiro. Tarefa que fica de fora vai para um plano novo, que passa pelo portão 2.

**RN-507 — Prova de que foi humano.** [Q 4.7] O CI (`trama verify-approvals`) DEVE recusar o PR quando uma aprovação: (a) foi criada num commit cujo autor é um bot e não tem `event_id`; (b) tem `event_id` que não corresponde a um evento de rótulo `trama:approved` feito por mantenedor; ou (c) tem hash diferente do documento.

**RN-508 — Aprovação no GitHub.** [Q 4.4] Quando um mantenedor põe `trama:approved` num PR de spec ou de plano do scaffold, um workflow sem modelo DEVE conferir o papel de quem pôs o rótulo, rodar `trama approve` com `source = GITHUB_LABEL` e o `event_id`, e fazer o commit do arquivo.

**RN-509 — O agente não aprova.** O agente NÃO DEVE criar, editar ou apagar arquivos em `.trama/approvals/`, nem chamar `trama approve` por ferramenta. Permissões, hook (RN-703) e CI (RN-507) aplicam essa regra em camadas.

**RN-510 — Escopo gravado na aprovação.** A aprovação de um plano DEVE gravar o campo `scope` com os globs de cada tarefa, para que os hooks leiam o escopo sem precisar interpretar YAML.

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

## 11. Portabilidade, distribuição e servidor

**RN-901 — Pastas das skills.** [Q 2.8] As skills DEVEM existir uma vez, em `skills/` na raiz do repositório base, que é a pasta de skills do plugin (RN-909). O Claude Code as lê pelo plugin. Para o Codex e o Copilot, `trama sync` DEVE gerar `.agents/skills/` a partir dessa fonte. (Mudado em 18/12/2026: antes a fonte era `.agents/skills/`, com links em `.claude/skills/`.)

**RN-902 — Sincronização.** `trama sync` DEVE gerar `.agents/skills/` a partir de `skills/` do plugin, por link ou, onde links não funcionarem, por cópia. O CI DEVE recusar uma cópia diferente da fonte. (Mudado em 18/12/2026: antes o sync recriava os links de `.claude/skills/`.)

**RN-903 — Frontmatter.** As skills PODEM usar campos exclusivos do Claude Code. Se uma ferramenta recusar esses campos, `trama sync` DEVE gerar para a pasta dela cópias só com os seis campos do padrão Agent Skills.

**RN-904 — Produto novo.** [Q 2.6] `trama-init` DEVE perguntar o nome, criar o repositório público do app no GitHub, cloná-lo em `app/`, apagar `_trama_dev/` e zerar `.trama/board.json` e `.trama/approvals/`. Ela NÃO DEVE gerar código de app (RN-103).

**RN-905 — Atualização.** [Q 2.9] Skills, subagentes e hooks DEVEM ser atualizados pelo plugin (RN-909), e não copiados para o scaffold. `trama update --version <tag>` DEVE baixar só os templates e a configuração da tag do repositório base, mostrar o diff e aplicar só o que você confirmar. Arquivo editado localmente NÃO DEVE ser sobrescrito sem confirmação.

**RN-906 — GitHub Actions.** [Q 8.4, 8.5, 8.6] Uma issue do scaffold com o rótulo `trama:plan` DEVE disparar a especificação e o plano em PR de rascunho. O workflow DEVE limitar a execução a `MAX_TURNS_PLAN` turnos e cada tarefa de implementação a `MAX_TURNS_IMPLEMENT` turnos e `JOB_TIMEOUT_MIN` minutos.

**RN-907 — Runner próprio.** [Q 8.7] O runner DEVE usar o Agent SDK com `setting_sources` incluindo `"project"`, modo `dontAsk` e lista fechada de ferramentas; DEVE conferir que a skill existe na lista `slash_commands` da mensagem inicial antes de despachar `/skill`; DEVE parar em cada portão; e DEVE rodar cada job num contêiner sem root, com rede só para a API, o GitHub e o registro de pacotes.

**RN-908 — Segredos no servidor.** O ambiente de execução no servidor DEVE receber só a chave da API e um token de GitHub App de curta duração, restrito a contents, issues e pull requests dos dois repositórios do produto.

**RN-909 — Plugin do Claude Code.** [Decisão do dono, 18/12/2026] O repositório base DEVE ser também um plugin e um marketplace do Claude Code: `.claude-plugin/plugin.json` com `name: "trama-agent"` e a mesma versão do pacote em `tools/trama/`, e `.claude-plugin/marketplace.json`, de nome `trama`, publicando o plugin em `"./"`. Skills ficam em `skills/<nome>/`, subagentes em `agents/` e hooks em `hooks/hooks.json`. As pastas das skills usam o nome final em inglês sem o prefixo `trama-`, porque o Claude Code já mostra `trama-agent:<nome>`. A skill `trama-agente` entra no plugin como `skills/agent/` (decisão do dono, 18/12/2026). Um dev DEVE conseguir instalar tudo com `/plugin marketplace add` e `/plugin install`, e um scaffold DEVE declarar o plugin em `extraKnownMarketplaces` e `enabledPlugins` do `.claude/settings.json`. A versão DEVE subir a cada mudança no plugin, porque o Claude Code guarda o plugin em cache pela versão e só atualiza um plugin instalado quando ela muda. Com `"source": "./"`, o marketplace segue o ref de onde foi adicionado; para fixar uma tag, a entrada DEVE usar uma fonte git com `ref`, ou o fixo fica num marketplace separado.

**RN-910 — Skill de entrada.** [Decisão do dono, 18/12/2026] O plugin DEVE ter a skill `using-trama`, que não faz trabalho: ela lê o estado nos arquivos (briefing, spec, plano, aprovações, quadro) e chama a skill da etapa seguinte, por uma tabela de roteamento escrita na própria skill. Ela NÃO DEVE chamar `approve`, `publish` nem `guided-test`; nesses portões DEVE dizer ao humano o comando exato a digitar, que no portão de aprovação é o comando de terminal da RN-503 (RN-509, RN-609). Enquanto a skill `publish` não existir, depois de uma revisão aprovada a `using-trama` DEVE dizer que a tarefa está pronta para publicar e abrir o PR só quando o humano pedir. Só `using-trama` e `orchestrate` PODEM chamar outra skill. Se o dev pedir para não usar a Trama numa tarefa, a skill obedece, e os hooks continuam valendo.

**RN-911 — Início de sessão.** Um hook `SessionStart` do plugin, com matcher `startup|clear|compact`, DEVE achar a pasta do projeto: a pasta da sessão ou a ancestral mais próxima que tenha `.trama/`. Então:

- na raiz de um projeto Trama, DEVE injetar o texto de `using-trama`;
- numa subpasta de um projeto Trama, como `app/`, DEVE injetar uma linha pedindo para abrir a sessão na raiz;
- no repositório base, reconhecido por `_trama_dev/`, NÃO DEVE rotear pela `using-trama`, porque a spec de produto não fica na raiz do template (RN-206); DEVE injetar uma linha que manda seguir `_trama_dev/CLAUDE.md`;
- fora de qualquer projeto Trama, DEVE injetar uma linha só, dizendo como começar um, com `/trama-agent:init` ou `/trama-agent:adopt` quando essas skills existirem;
- se não conseguir ler `using-trama`, DEVE dizer isso e mandar carregá-la pelo Skill tool, sem afirmar que a pasta não é um projeto Trama.

O hook DEVE usar só a biblioteca padrão (RN-701) e rodar com `python3`, caindo para `python` e `py -3` quando ele falta, para funcionar no Git Bash do Windows. Os guardas do plugin DEVEM usar a mesma pasta do projeto: saem com 0 sem agir só fora de qualquer projeto Trama, e dentro dele continuam falhando fechado (RN-706).

**RN-912 — CLI instalado.** Fora do repositório base, as skills DEVEM chamar o CLI como `trama …`, instalado por `uv tool install` a partir da tag do repositório base. O hook `SessionStart` DEVE conferir se `trama --version` é igual à versão do plugin e, se não for, dizer o comando que corrige.

## 12. Avaliação

**RN-1001 — Testes ocultos.** Cada tarefa de avaliação DEVE ter testes que o agente não vê, rodados depois da implementação.

**RN-1002 — Benchmark.** [Q 9.1, 9.2, 9.3] O benchmark DEVE comparar a Trama com o mesmo briefing no Claude Code sem as skills, com um modelo leve e um forte, em três domínios, com `BENCHMARK_RUNS` execuções por combinação.

**RN-1003 — Métricas.** Cada execução DEVE registrar: testes ocultos aprovados (%), violações de contrato de camadas, achados de segurança, intervenções humanas, tokens, custo em dólar e minutos.

**RN-1004 — Meta do piloto.** [Q 9.4] No piloto de produto novo, pelo menos `PILOT_GREEN_TARGET` das tarefas DEVEM chegar verdes sem intervenção depois da aprovação do plano.

**RN-1005 — Resultado ruim também sai.** Execuções em que a Trama foi pior que a linha de base DEVEM aparecer no relatório publicado.

## 13. Parâmetros

| Parâmetro | Padrão | Usado em | Origem |
|---|---|---|---|
| `MAX_QUESTIONS_PER_BLOCK` | 4 | RN-303 | [Q 3.3] |
| `MAX_FILES_PER_TASK` | 5 | RN-402 | [Q 3.5] |
| `HOOK_TIMEOUT_MS` | 200 | RN-701 | [Q 5.4] |
| `MAX_STOP_RETRIES` | 3 | RN-705 | [Q 5.3] |
| `STOP_OUTPUT_LINES` | 40 | RN-705 | plano |
| `CI_WARN_DAYS` | 7 | RN-810 | [Q 7.6] |
| `MAX_TURNS_PLAN` | 40 | RN-906 | [Q 8.6] |
| `MAX_TURNS_IMPLEMENT` | 60 | RN-906 | [Q 8.6] |
| `JOB_TIMEOUT_MIN` | 45 | RN-906 | [Q 8.6] |
| `DOCS_LANGUAGE` | pt-BR | RN-105 | [Q 1.9] |
| `PILOT_GREEN_TARGET` | 0,70 | RN-1004 | [Q 9.4] |
| `BENCHMARK_RUNS` | 3 | RN-1002 | [Q 9.3] |

Cada scaffold PODE mudar um parâmetro na seção `[params]` de `.trama/config.toml`. O CLI DEVE usar o padrão desta tabela quando o parâmetro não estiver lá.

## 14. Em aberto

- [Q 1.3] Conta e nome do repositório base (proposta: `Ryan-R-C/trama`). Bloqueia a tarefa T-28 (template no GitHub).
- [Q 9.5] Stack do piloto de produto novo (proposta: Python com FastAPI e PostgreSQL). Bloqueia a tarefa T-27 (teste de aceite).
