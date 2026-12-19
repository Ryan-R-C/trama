# Plano de execução no Claude Code

Este plano quebra as 5 fases em tarefas do tamanho de uma sessão do Claude Code: cada uma tem arquivos, prompt de partida e critério de pronto. A partir da tarefa T-14 a própria Trama passa a planejar e aprovar o resto do trabalho.

A Trama é um repositório base: o pacote do CLI fica em `tools/trama/` (com o próprio `pyproject.toml`) e as skills ficam em `.agents/skills/`, com um link para cada uma em `.claude/skills/`. Onde as tabelas abaixo dizem `src/trama/` e `skills/`, leia esses caminhos. Os nomes de skills e comandos desta aba são os provisórios em português; os finais, em inglês, estão em Decisões fechadas, na aba Visão geral. Desde a decisão de dois repositórios, "o app" é o repositório na pasta app/ do scaffold. A documentação da própria Trama (regras de negócio, este roadmap e o CLAUDE.md de desenvolvimento) fica em \_trama\_dev/: onde esta aba diz docs/roadmap.md, leia \_trama\_dev/docs/roadmap.md.

## Como trabalhar em cada sessão

Cada tarefa é uma sessão do Claude Code, uma branch e um PR. A sessão começa em modo de planejamento e só edita arquivos depois que você aprova o plano que ela mostra.

**Rotina de uma tarefa**

1. Crie a branch: `git switch -c t-11-trama-plano`. Para duas tarefas em paralelo, use um worktree por tarefa.
2. Abra o Claude Code na raiz já em modo de planejamento: `claude --permission-mode plan` (ou Shift+Tab dentro da sessão).
3. Cole o prompt modelo abaixo, preenchido com os dados da tarefa.
4. Leia o plano que o Claude mostrar, corrija o que estiver errado e aprove.
5. Deixe implementar. Até a T-17 rode `make check` à mão; depois disso o hook de fim de turno roda sozinho.
6. Revise o diff com a skill embutida `/code-review` e peça os ajustes.
7. Faça commit no padrão Conventional Commits, atualize o CHANGELOG e abra o PR com `gh pr create`.
8. Rode `/clear` antes da próxima tarefa, para não arrastar contexto de uma tarefa para outra.

**Prompt modelo**

```text
Tarefa T-11 do plano de execução da Trama (docs/roadmap.md).
Objetivo: <uma frase>.
Arquivos que você pode criar ou editar: <lista>.
Pronto quando: <critérios da tabela>.
Antes de editar, leia AGENTS.md e os arquivos citados e me mostre o plano:
arquivos, passos e como vai verificar cada critério.
Não mexa em nada fora da lista sem perguntar.
No fim, rode `make check` e mostre a saída.
```

**Definição de pronto (vale para toda tarefa)**

- [ ] `make check` verde: ruff, mypy, pytest, import-linter e gitleaks.
- [ ] Um teste para cada comportamento novo, inclusive os casos de bloqueio dos hooks.
- [ ] CHANGELOG atualizado na seção "Não lançado".
- [ ] SKILL.md, script ou README da pasta atualizado.
- [ ] PR com objetivo, como testar e riscos.

**Quando a Trama passa a construir a si mesma:** até a T-13 você planeja com o modo de planejamento do próprio Claude Code. A partir da T-14, cada tarefa passa por `/trama-plano` e `/trama-aprovar` dentro do repositório da Trama, e o hook de escopo fica ligado. Os atritos que aparecerem viram tarefas no quadro; é o teste mais honesto do produto.

## Fase 0 · Fundação (semana 1)

A fase 0 deixa o repositório pronto para o Claude Code trabalhar com segurança: regras escritas, permissões travadas e um `make check` que o CI também roda. A Trama é um pacote Python gerenciado com uv, porque o CLI, os hooks e o primeiro preset usam a mesma linguagem.

| ID | Tarefa | Arquivos | Pronto quando |
| --- | --- | --- | --- |
| T-01 | Esqueleto do repositório | `pyproject.toml`, `src/trama/__init__.py`, `tests/`, `LICENSE` (MIT), `README.md`, `CHANGELOG.md`, `docs/roadmap.md` (cópia desta aba) | `uv sync` e `uv run pytest` rodam; pacote importa |
| T-02 | Regras para agentes | `AGENTS.md`, `CLAUDE.md` | AGENTS.md com até 150 linhas; CLAUDE.md só importa o AGENTS.md e lista os comandos |
| T-03 | Permissões e sandbox | `.claude/settings.json`, `.gitignore` | Claude não lê `.env` em teste manual; `git push` pede confirmação |
| T-04 | Checagens locais | `Makefile`, `.pre-commit-config.yaml`, `.importlinter`, configuração de ruff e mypy no `pyproject.toml` | `make check` roda as 5 checagens e falha se qualquer uma falhar |
| T-05 | CI e proteção da main | `.github/workflows/check.yml`, regra de proteção da branch main | PR sem check verde não pode ser mesclado |

**Conteúdo do AGENTS.md (T-02)**

- O que é a Trama em 3 linhas e onde está o roadmap.
- Mapa de pastas: `skills/`, `agents/`, `hooks/`, `templates/`, `stacks/`, `src/trama/` (CLI e contratos), `runner/`, `evals/`.
- Comandos: `uv sync`, `make check`, `uv run pytest -k <nome>`, `uv run trama --help`.
- Regras: toda skill tem teste ou eval; todo hook tem teste com payload JSON; nada de dependência nova sem dizer por quê no PR; textos das skills em português, nomes de código em inglês.
- O que nunca fazer: editar `.trama/approvals/`, ler `.env`, rodar `git push` sem pedir.

**`.claude/settings.json` (T-03)**

```json
{
  "permissions": {
    "allow": [
      "Bash(make check)",
      "Bash(uv run pytest *)",
      "Bash(uv run ruff *)",
      "Bash(uv run mypy *)",
      "Bash(uv run trama *)",
      "Bash(git switch *)",
      "Bash(git add *)",
      "Bash(git commit *)"
    ],
    "ask": ["Bash(git push *)", "Bash(gh pr create *)"],
    "deny": [
      "Read(.env)",
      "Read(.env.*)",
      "Read(!.env.example)",
      "Read(secrets/**)",
      "Read(**/*.pem)",
      "Edit(.trama/approvals/**)",
      "Bash(curl *)",
      "Bash(wget *)"
    ]
  },
  "sandbox": {
    "enabled": true,
    "allowUnsandboxedCommands": false,
    "network": { "allowedDomains": ["github.com", "pypi.org", "files.pythonhosted.org"] }
  }
}
```

Regras de Bash por texto são frágeis: um `sh -c` ou um caminho absoluto escapa delas. Por isso o sandbox fica ligado; as regras de leitura negada também entram na configuração do sandbox, e ele vale para qualquer comando de shell. No Linux e no WSL2 o sandbox precisa de `bubblewrap` e `socat`; no Windows nativo ele não roda.

**`Makefile` (T-04)**

```makefile
check:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy src
	uv run pytest -q
	uv run lint-imports
	gitleaks detect --no-banner --redact
```

**`.github/workflows/check.yml` (T-05):** um job em `pull_request` e `push` na main que instala uv e gitleaks e roda `make check`. Na proteção da main, marque esse job como obrigatório e exija PR para todo merge.

## Contratos de arquivo

Skills, hooks, CLI e runner conversam só por arquivos no repositório, nunca pela memória da conversa. Definir esses formatos antes das skills é o que mantém o fluxo coeso entre sessões, ferramentas e máquinas. A T-06 transforma cada formato abaixo em modelo pydantic, JSON Schema em `src/trama/schemas/` e no comando `trama validate`.

**1. Aprovação: `.trama/approvals/<tipo>-<id>-<data>.json`**

```json
{
  "versao": 1,
  "tipo": "plano",
  "documento": "docs/plans/003-limite-por-coluna.md",
  "sha256": "9f2c41…",
  "aprovado_por": "Ryan Costa <ryan@exemplo.com>",
  "em": "2026-12-14T15:02:11-03:00",
  "origem": "local",
  "observacoes": "Aprovado sem a T-003-4; fica para o próximo plano."
}
```

- `tipo`: `spec`, `plano` ou `pr`. `origem`: `local`, `github-label` ou `runner`.
- O hash é do documento normalizado (fim de linha LF, sem espaços no fim das linhas). Mudou o documento, a aprovação deixa de valer.
- Cada aprovação é um arquivo novo; vale a mais recente cujo hash bate com o documento atual. O histórico fica no git.
- O CI (`trama verify-approvals`) recusa o PR se um arquivo de aprovação foi criado num commit do bot ou do agente, ou se o hash não bate. É essa checagem, e não o hook, que impede o agente de aprovar a si mesmo.

**2. Quadro: `.trama/board.json`**

```json
{
  "versao": 1,
  "colunas": ["Ideias", "Spec", "Plano", "Aprovado", "Fazendo", "Revisão", "Feito"],
  "cartoes": [
    {
      "id": "T-003-2",
      "titulo": "Recusar cartão quando a coluna está cheia",
      "coluna": "Fazendo",
      "plano": "docs/plans/003-limite-por-coluna.md",
      "rn": ["RN-07"],
      "branch": "t-003-2-coluna-cheia",
      "pr": null,
      "atualizado_em": "2026-12-14T16:40:00-03:00"
    }
  ]
}
```

O cartão só se move pelo comando `trama board move`, que confere a transição:

| De | Para | Exige |
| --- | --- | --- |
| Ideias | Spec | Briefing em `docs/spec/00-briefing.md` |
| Spec | Plano | Aprovação válida da spec (portão 1) |
| Plano | Aprovado | Aprovação válida do plano (portão 2) |
| Aprovado | Fazendo | Branch criada com o ID da tarefa no nome |
| Fazendo | Revisão | `make check` verde e PR aberto |
| Revisão | Feito | PR mesclado (portão 3) |

**3. Especificação: `docs/spec/`**

- `00-briefing.md` (o pedido original), `01-objetivos.md` (objetivos em ordem de prioridade, público, prazo, suposições), `02-regras.md` (RN numeradas), `03-fora-de-escopo.md`.
- Cada regra de negócio segue este molde:

```markdown
### RN-07 · Coluna cheia recusa cartão
Regra: uma coluna com limite N não aceita o cartão N+1.
Exemplo: limite 3 e 3 cartões; mover um quarto devolve "Coluna cheia (3/3)".
Teste esperado: test_rn07_recusa_cartao_acima_do_limite
Origem: entrevista de 2026-12-12
```

**4. Plano: `docs/plans/NNN-slug.md`**

```yaml
---
id: "003"
titulo: Limite de cartões por coluna
spec_sha256: 41ab07…
rn: [RN-07, RN-08]
tarefas:
  - id: T-003-1
    titulo: Campo de limite no model e migração
    camada: model
    arquivos: [app/models/column.py, migrations/versions/*_column_limit.py, tests/models/test_column.py]
    aceite: ["limite aceita nulo ou de 1 a 50"]
    testes: [test_rn08_limite_entre_1_e_50]
  - id: T-003-2
    titulo: Recusar cartão quando a coluna está cheia
    camada: service
    arquivos: [app/services/card_service.py, tests/services/test_card_service.py]
    aceite: ["mover para coluna cheia devolve erro 409 com a mensagem da RN-07"]
    testes: [test_rn07_recusa_cartao_acima_do_limite]
riscos: ["migração em tabela grande; rodar fora do horário de pico"]
---
```

O corpo do plano explica o contexto em até uma página. A lista `arquivos` aceita glob e é exatamente o que o hook de escopo libera para edição naquela tarefa.

**5. ADR: `docs/adr/NNNN-titulo.md`** com Título, Status (proposta, aceita, substituída), Contexto, Opções consideradas, Decisão e Consequências, em até uma página.

## Fase 1a · Especificação, plano e aprovação (semanas 2 e 3)

A fase 1a entrega a metade "pensar" do fluxo: entrevista, regras, arquitetura, plano e o registro de aprovação. Cada skill é escrita em `.agents/skills/` e ganha um link em `.claude/skills/`, então fica disponível na sessão do Claude Code assim que é salva.

| ID | Tarefa | Arquivos | Pronto quando |
| --- | --- | --- | --- |
| T-06 | Contratos em código | `src/trama/contracts/`, `src/trama/schemas/*.json`, `src/trama/cli.py` (`trama validate`) | Exemplos da seção anterior passam; 10 arquivos inválidos falham com mensagem que diz o campo e o motivo |
| T-07 | Templates | `templates/` (briefing, objetivos, regras, fora-de-escopo, plano, adr, pr) | Um plano feito a partir do template passa no `trama validate` |
| T-08 | Skill trama-entrevista | `skills/trama-entrevista/SKILL.md` | Dois briefings de teste geram objetivos sem requisito inventado (checklist na PR) |
| T-09 | Skill trama-regras | `skills/trama-regras/SKILL.md` | Toda RN tem regra, exemplo e teste esperado; o validador confere |
| T-10 | Skill trama-arquitetura | `skills/trama-arquitetura/SKILL.md` | Uma ADR por decisão; preset escolhido registrado na spec |
| T-11 | Skill trama-plano e `trama plan new` | `skills/trama-plano/`, `src/trama/plans.py` | Plano válido; cada tarefa em uma camada e com até 5 arquivos; um cartão por tarefa no quadro |
| T-12 | Skill trama-aprovar, `trama approve` e `trama verify-approvals` | `skills/trama-aprovar/`, `src/trama/approvals.py` | Editar o documento invalida a aprovação; `verify-approvals` falha em aprovação criada por commit de bot |
| T-13 | Skill trama-quadro e `trama board` | `skills/trama-quadro/`, `src/trama/board.py` | Transição fora da tabela é recusada com a exigência que falta |

**Como escrever cada SKILL.md**

- `name` e `description` são os campos do padrão; a descrição começa pelo caso de uso principal, porque o Claude Code corta descrição e `when_to_use` em 1.536 caracteres na lista de skills.
- Campos exclusivos do Claude Code (`disable-model-invocation`, `context`, `agent`, `argument-hint`) ficam só onde fazem diferença; na fase 2 o instalador gera versões sem eles para as outras ferramentas.
- Corpo em passos numerados, com entrada, saída e o que fazer quando falta informação. Material longo (exemplos, checklists) vai para arquivos ao lado do SKILL.md, que só entram no contexto quando a skill os lê.
- Sem humano na sessão (servidor), a skill não pergunta: grava a suposição marcada como "Padrão — revisar" e segue.

**trama-entrevista (T-08)**

- *Descrição:* conduz a entrevista inicial de um projeto ou feature e grava briefing e objetivos em `docs/spec/`. Use quando alguém descrever uma ideia ou colar uma tarefa sem spec.
- *Passos:* (1) se já existe `00-briefing.md`, ler e só completar lacunas; (2) gravar o pedido original sem reescrever; (3) perguntar em blocos de até 4 perguntas, com a recomendação como primeira opção: problema, público, objetivos em ordem, prazo, restrições; (4) escrever `01-objetivos.md` pelo template; (5) listar perguntas em aberto no fim; (6) mover o cartão para Spec com `uv run trama board move`.

**trama-regras (T-09)**

- *Passos:* ler objetivos; escrever uma RN por comportamento, no molde da seção de contratos; separar o que fica fora de escopo; perguntar quando duas leituras forem possíveis; rodar `uv run trama validate docs/spec`.

**trama-arquitetura (T-10)**

- *Passos:* escolher o preset (no MVP, `fastapi-mvc`); listar entidades e relações; integrações externas; onde roda e como faz deploy; uma ADR por decisão que tenha alternativa real; atualizar a seção de comandos do AGENTS.md do projeto.

**trama-plano (T-11), arquivo completo**

```markdown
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
```

**trama-aprovar (T-12), arquivo completo**

```markdown
---
name: trama-aprovar
description: Registra a aprovação humana de uma spec, de um plano ou de um PR.
disable-model-invocation: true
argument-hint: "[spec|plano|pr] [caminho]"
allowed-tools: Bash(uv run trama approve *)
---

Resultado do registro:

!`uv run trama approve $ARGUMENTS`

Mostre o resultado acima em uma frase. Se houver erro, diga o que falta e não tente aprovar de outro jeito.
```

Dois detalhes fazem a aprovação ficar nas suas mãos. Com `disable-model-invocation: true`, só você dispara a skill digitando o comando. E a sintaxe `!` roda o `trama approve` quando a skill é carregada, antes de o modelo ver qualquer coisa, então não é o modelo quem grava o arquivo. O `trama approve` pega o nome do aprovador do `git config`. Se o sandbox ou uma regra bloquear o comando, rode `uv run trama approve plano <caminho>` no seu próprio terminal; o resultado é o mesmo.

**trama-quadro (T-13):** injeta `uv run trama board show` com `!` e só move cartões pelo CLI, que aplica a tabela de transições.

## Fase 1b · Hooks e subagentes (semana 4)

Os hooks transformam as regras do fluxo em bloqueios reais: o agente simplesmente não consegue editar código fora do plano aprovado nem ler um `.env`. Eles são scripts Python só com a biblioteca padrão, para rodar em menos de 200 ms, e ficam em `.trama/hooks/` no projeto que usa a Trama.

| ID | Tarefa | Arquivos | Pronto quando |
| --- | --- | --- | --- |
| T-14 | Hook guarda-escopo | `hooks/guarda_escopo.py`; `trama approve plano` passa a gravar o escopo de cada tarefa no arquivo de aprovação | Edição fora da lista da tarefa é bloqueada com a lista permitida na mensagem. Daqui em diante a Trama se constrói pelo próprio fluxo |
| T-15 | Hook guarda-segredos | `hooks/guarda_segredos.py`, `templates/pre-commit-config.yaml` | Leitura de `.env`, `*.pem` ou chaves bloqueada; gitleaks barra o commit |
| T-16 | Hook formatar | `hooks/formatar.py` | Arquivo editado sai formatado (ruff para Python, prettier para TS) |
| T-17 | Hook checar-no-fim | `hooks/checar_no_fim.py` | Turno com teste quebrado não termina; após 3 tentativas o hook desiste e avisa |
| T-18 | Subagentes | `agents/*.md` (5 arquivos) | Cada um aparece em `/agents` e respeita as ferramentas declaradas |
| T-19 | Testes dos hooks | `tests/hooks/`, payloads em `tests/hooks/payloads/*.json`, comando `trama hooks test` | Todos os casos da lista abaixo cobertos |

**Como os hooks decidem.** O Claude Code passa um JSON pela entrada padrão com `tool_name`, `tool_input`, `cwd` e `session_id`. Num hook `PreToolUse`, sair com código 2 bloqueia a ferramenta e devolve o texto do stderr ao modelo como motivo. Num hook `Stop`, o código 2 impede o fim do turno e devolve o stderr como instrução. Outros códigos de erro não bloqueiam, então o hook deve tratar as próprias exceções e sair com 2 quando não conseguir decidir.

**guarda\_escopo.py (PreToolUse, Edit|Write)**

1. Lê `tool_input.file_path`. Caminhos fora de `app/` (o repositório do app) passam direto.
2. Descobre a tarefa pela branch atual do repositório em app/ (`t-003-2-coluna-cheia` vira `T-003-2`). Sem tarefa na branch, bloqueia: "Crie a branch da tarefa antes de editar código".
3. Procura a aprovação mais recente do plano e recalcula o hash do arquivo. Sem aprovação ou com hash diferente, bloqueia e manda pedir `/trama-aprovar`.
4. Libera se o caminho casa com um glob do escopo da tarefa; senão bloqueia listando os arquivos permitidos e sugerindo atualizar o plano.

**guarda\_segredos.py (PreToolUse, Read|Edit|Write|Bash)**

- Bloqueia caminhos e comandos que citem `.env`, `*.pem`, `id_rsa`, `secrets/` ou os padrões extras de `.trama/segredos.txt`; deixa passar `.env.example`.
- Bloqueia Edit e Write em `.trama/approvals/` e comandos Bash com `trama approve`: aprovação é só pela skill que você dispara ou pelo seu terminal.

**formatar.py (PostToolUse, Edit|Write):** roda `ruff format` e `ruff check --fix` em `.py` e `prettier --write` em `.ts` e `.tsx`. Nunca bloqueia.

**checar\_no\_fim.py (Stop)**

1. Se nada mudou desde o último commit (`git status --porcelain` vazio), sai com 0.
2. Roda `make check`. Verde, sai com 0.
3. Vermelho, escreve no stderr as últimas 40 linhas de falha e sai com 2, e o Claude continua corrigindo.
4. Conta as tentativas por `session_id` em `.trama/tmp/`. Na quarta falha seguida, sai com 0 e imprime "Checks ainda falhando depois de 3 tentativas; preciso de você", para não entrar em laço.

**Bloco de hooks no `.claude/settings.json` do projeto**

```json
{
  "hooks": {
    "PreToolUse": [
      { "matcher": "Edit|Write",
        "hooks": [{ "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/.trama/hooks/guarda_escopo.py\"" }] },
      { "matcher": "Read|Edit|Write|Bash",
        "hooks": [{ "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/.trama/hooks/guarda_segredos.py\"" }] }
    ],
    "PostToolUse": [
      { "matcher": "Edit|Write",
        "hooks": [{ "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/.trama/hooks/formatar.py\"" }] }
    ],
    "Stop": [
      { "hooks": [{ "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/.trama/hooks/checar_no_fim.py\"", "timeout": 600 }] }
    ]
  }
}
```

**Subagentes (T-18)**

| Subagente | Ferramentas | Modelo | Modo | Função |
| --- | --- | --- | --- | --- |
| explorador | Read, Grep, Glob | haiku | plan | Mapeia o código e devolve arquivos e padrões encontrados |
| planejador | Read, Grep, Glob, Bash | inherit | default | Redige o plano no servidor, onde não há conversa |
| implementador | Read, Grep, Glob, Edit, Write, Bash | inherit | acceptEdits | Implementa uma tarefa; `maxTurns: 60`; `isolation: worktree` quando houver tarefas em paralelo |
| revisor-arquitetura | Read, Grep, Glob, Bash | opus | plan | Confere o diff contra MVC, plano e ADRs; devolve achados com arquivo e linha |
| revisor-seguranca | Read, Grep, Glob, Bash | opus | plan | Procura injeção, falha de autorização, segredo, dependência vulnerável e validação ausente |

Cada arquivo tem `name` e `description` obrigatórios, e a descrição diz quando delegar. Os revisores também levam `disallowedTools: Edit, Write`, para nunca "consertar" o que deviam só apontar. Um subagente roda com contexto próprio e devolve só o resumo, o que mantém a sessão principal enxuta.

**Casos de teste dos hooks (T-19)**

- [ ] Edição dentro do escopo passa; fora do escopo bloqueia com a lista permitida.
- [ ] Plano sem aprovação bloqueia; plano editado depois da aprovação bloqueia.
- [ ] Branch sem ID de tarefa bloqueia edição em `app/`.
- [ ] Leitura de `.env` bloqueia; leitura de `.env.example` passa.
- [ ] Escrita em `.trama/approvals/` bloqueia.
- [ ] Stop com teste quebrado devolve 2; na quarta vez devolve 0 com aviso.
- [ ] JSON malformado na entrada faz o guarda-escopo bloquear, nunca liberar.

## Fase 1c · Implementação, revisão e preset MVC (semana 5)

A fase 1c entrega a metade "fazer" do fluxo e fecha o MVP com um teste de aceite real: construir a API do Quadro Vivo do zero, só pela Trama.

| ID | Tarefa | Arquivos | Pronto quando |
| --- | --- | --- | --- |
| T-20 | Templates de camadas por stack | `.trama/templates/layers/` (import-linter para Python, dependency-cruiser para JS e TS) | Em dois apps de exemplo (Python e TypeScript), o contrato gerado entra no CI do app e um import proibido quebra o check |
| T-21 | Skill trama-iniciar e `trama init` | `skills/trama-iniciar/`, `src/trama/init.py` | Cópia nova do repositório base vira o scaffold do produto, com o repositório do app criado em app/ e `.trama/` em um comando |
| T-22 | Skill trama-implementar e `trama task show` | `skills/trama-implementar/`, `src/trama/tasks.py` | Tarefa de exemplo implementada com testes antes do código e dentro do escopo |
| T-23 | Skill trama-revisar | `skills/trama-revisar/` (SKILL.md e `checklist.md`) | Relatório com achados classificados; achado "bloqueia" impede a publicação |
| T-24 | Skill trama-teste-guiado | `skills/trama-teste-guiado/` | Roteiro com veredito por passo; passo reprovado vira cartão novo |
| T-25 | Skill trama-publicar | `skills/trama-publicar/`, `templates/pr.md` | PR aberto com links para spec, plano, RN e revisão; cartão em Revisão |
| T-26 | Skill trama-explicar | `skills/trama-explicar/` | Responde perguntas citando RN, ADR e arquivo com linha |
| T-27 | Teste de aceite: Quadro Vivo API | repositório novo `quadro-vivo-api`, `evals/piloto-quadro-vivo.md` | Portão 1 abaixo atendido |

**Exemplo: contrato de camadas que a skill de arquitetura gera para um app Python (T-20)**

```text
app/
├── main.py            # cria o app e registra os controllers
├── core/              # config (pydantic-settings) e sessão do banco
├── models/            # SQLAlchemy: tabelas e relações, sem regra de negócio
├── repositories/      # consultas; recebem a sessão por parâmetro
├── services/          # regras de negócio (RN), sem FastAPI nem SQL
├── controllers/       # APIRouter: valida entrada, chama service, devolve view
└── views/             # schemas pydantic de entrada e saída
migrations/            # Alembic
tests/models/  tests/services/  tests/controllers/
```

```ini
[importlinter]
root_package = app
include_external_packages = True

[importlinter:contract:camadas]
name = Camadas MVC
type = layers
layers =
    app.controllers
    app.services
    app.repositories
    app.models

[importlinter:contract:views]
name = Só controllers usam views
type = forbidden
source_modules =
    app.services
    app.repositories
    app.models
forbidden_modules =
    app.views
    fastapi
```

Com esse contrato, um controller que consulta o banco direto ou um service que importa FastAPI quebram o CI. É o "MVC imposto por regra" que faltou ao `main.js` de 1.234 linhas do Quadro Vivo.

**trama-implementar (T-22)**

- *Frontmatter:* `argument-hint: "[ID da tarefa]"`; `allowed-tools` com `Bash(uv run trama *)` e `Bash(make check)`.
- *Contexto injetado:* uma linha `!` que roda `uv run trama task show $0` traz a tarefa, o escopo, as RN com exemplo e o estado da aprovação.
- *Passos:* (1) parar se a aprovação não for válida; (2) criar a branch da tarefa e mover o cartão para Fazendo; (3) escrever primeiro os testes nomeados pelas RN e ver que falham; (4) implementar na ordem model, repository, service, controller, view; (5) se precisar de arquivo fora do escopo, parar e pedir atualização do plano; (6) rodar `make check`; (7) resumir o que mudou e sugerir `/trama-revisar`.

**trama-revisar (T-23)**

- Delega em paralelo para `revisor-arquitetura` e `revisor-seguranca`, cada um com o diff da branch, o plano e o `checklist.md`.
- Consolida em `docs/reviews/<ID>.md` com três níveis: **bloqueia** (viola RN, MVC ou segurança), **corrigir** (bug provável) e **sugestão**.
- Checklist de segurança: entrada validada nas views, autorização checada no service, nenhum SQL montado com texto do usuário, nenhum segredo em log, erros sem stack trace para o cliente, dependência nova justificada.

**trama-teste-guiado (T-24):** com `disable-model-invocation: true`. Gera `docs/testes/<ID>.md` com passos (comando HTTP ou ação na tela), resultado esperado e um campo de veredito que você preenche; depois lê o arquivo, registra o resultado e cria cartão para cada passo reprovado.

**trama-publicar (T-25):** com `disable-model-invocation: true`, porque faz push. Confere `make check` verde e revisão sem "bloqueia", atualiza CHANGELOG e `docs/memoria.md` (decisões e aprendizados da tarefa), faz push e abre o PR com `gh pr create` pelo template, e grava o link do PR no cartão.

**trama-explicar (T-26):** com `context: fork` e `agent: Explore`, roda num subagente só de leitura e não polui a sessão principal.

**Teste de aceite (T-27)**

Escopo do piloto, tirado do README do Quadro Vivo: quadros (até 10), colunas (1 a 8, com limite opcional), cartões (título de 1 a 100 caracteres, descrição até 1.000, prazo), mover e reordenar, situação do prazo (vencido, vence hoje), arquivar e restaurar.

Portão 1, todos obrigatórios:

- [ ] Fluxo inteiro, da entrevista ao último PR, sem editar código à mão.
- [ ] Zero violações do import-linter nos PRs mesclados.
- [ ] Toda RN da spec com teste que a cita pelo número.
- [ ] Meta: 70% das tarefas verdes sem você intervir depois da aprovação do plano.
- [ ] Métricas registradas em `evals/piloto-quadro-vivo.md`: tarefas, tentativas do hook de fim, achados por revisor, tokens, custo e minutos por tarefa.

## Fase 2 · Repositório base, projeto existente e portabilidade (semanas 6 e 7)

A fase 2 transforma a Trama num repositório base que serve aos dois começos: um produto novo nasce de uma cópia dele, e um projeto existente sem IA recebe o mesmo setup sem perder nada do que já tem. Na mesma fase o fluxo passa a funcionar no Codex e no GitHub Copilot.

| ID | Tarefa | Arquivos | Pronto quando |
| --- | --- | --- | --- |
| T-28 | Repositório base como template | configuração do repositório no GitHub, `README.md`, `_trama_dev/`, `tools/trama/novo.py` | "Use this template" (ou `gh repo create meu-app --template <você>/trama`) seguido de `/trama-iniciar` gera o scaffold do produto, sem os arquivos de desenvolvimento da Trama, e cria o repositório público do app em app/ |
| T-29 | Pastas por ferramenta | `.agents/skills/` gerada a partir de `skills/` do plugin, `.trama/targets.toml`, `trama sync` | Codex e Copilot listam as mesmas skills que o plugin mostra no Claude Code; sem suporte a links, `trama sync` copia e o CI recusa cópias divergentes |
| T-30 | Skill trama-adotar e `trama adotar` | `.agents/skills/trama-adotar/`, `tools/trama/adotar.py` | Para um repositório existente, `--dry-run` mostra o scaffold que seria criado; sem a flag, cria o scaffold com o repositório em `app/` e só abre no app um PR com o job de CI |
| T-31 | Guardas portáteis e `trama doctor` | `trama scope check --staged` no pre-commit e no CI, `tools/trama/doctor.py` | Commit fora do escopo falha em qualquer ferramenta; o `doctor` aponta o que falta |
| T-32 | Atualização a partir do base | `trama update --version <tag>` | Projeto derivado recebe os templates e a configuração de uma tag nova, com diff antes; skills, subagentes e hooks vêm do plugin (RN-905); arquivo editado localmente nunca é sobrescrito sem confirmação |
| T-33 | Teste de aceite duplo | `_trama_dev/evals/adocao.md`, `_trama_dev/evals/portabilidade.md` | Portão 2: o piloto de projeto existente passa 3 tarefas pelo fluxo, e uma tarefa do Quadro Vivo fica verde no Codex e no Claude Code |

**Produto novo (T-28)**

- O repositório base é marcado como template no GitHub. Cada produto ganha um scaffold público feito a partir dele, que não recebe as atualizações do base sozinho; é para isso que existe a T-32.
- `/trama-iniciar` pergunta o nome, cria o repositório público do app no GitHub com `gh repo create`, clona em `app/`, põe `app/` no `.gitignore` do scaffold, apaga `_trama_dev/` e zera `.trama/board.json` e `.trama/approvals/`. Nenhum código de app é gerado: a stack sai da conversa de arquitetura.

**Projeto existente sem IA (T-30)**

A adoção acontece em dois tempos: primeiro o agente entende e documenta o sistema sem mudar código; depois as proteções ligam aos poucos, valendo para o código novo, e o legado vira cartões de dívida.

`trama adotar`, comando sem modelo, rodado com `uvx --from git+https://github.com/<você>/trama trama adotar <repositório>`:

1. Cria ao lado um scaffold novo a partir do base (`<nome>-trama`, público).
2. Coloca o repositório existente em `app/`, por clone ou pelo caminho local, sem tocar no histórico dele.
3. Detecta a stack do app (pyproject, package.json, pom.xml e outros) e grava em `.trama/config.toml` o comando de checagem, como `npm test`, que os hooks passam a usar no lugar de `make check`.
4. Abre no app um PR que só acrescenta o job de CI da Trama em modo aviso: aparece no log, mas não bloqueia o merge.
5. Com `--dry-run`, mostra tudo isso antes de fazer.

`/trama-adotar`, skill com modelo:

1. Mapear sem editar: o subagente explorador levanta stack, comandos de build e teste, pastas, camadas, testes existentes e trechos sem teste, e grava tudo em `docs/spec/00-estado-atual.md`.
2. Rodar cada comando encontrado e registrar se funcionou; comando quebrado vira cartão, não suposição.
3. Escrever o AGENTS.md, ou completar o que já existe, só com o que foi verificado.
4. Extrair as regras de negócio que o código já aplica, como RN com origem `arquivo:linha` e a marca "Padrão — revisar", em `docs/spec/02-regras.md`.
5. Registrar a arquitetura como ela é na ADR 0001 e propor regras de camada que valem só para código novo; cada desvio do código atual vira um cartão de dívida no quadro.
6. Pedir o portão 1 sobre o estado atual: você aprova o mapa e as RN antes de qualquer tarefa.
7. Antes da primeira tarefa que mexer num módulo sem teste, escrever testes de caracterização que travem o comportamento atual.

Os hooks guarda-segredos e formatar ficam ligados desde o primeiro dia. Depois de uma semana sem falso positivo, os jobs do CI passam de aviso para bloqueio.

**Pastas por ferramenta (T-29)**

- Conferido em 9 de dezembro de 2026: o Codex lê `.agents/skills/` e segue links simbólicos; o Copilot lê `.github/skills/`, `.claude/skills/` ou `.agents/skills/`; o Claude Code lê `.claude/skills/`.
- Fonte única em `skills/` do plugin (RN-901, mudada em 18/12/2026). O Claude Code lê as skills pelo plugin. `trama sync` gera `.agents/skills/` para o Codex e o Copilot, por link ou por cópia, e o CI confere que as cópias batem.
- O frontmatter mantém os campos extras do Claude Code (`disable-model-invocation`, `context`, `agent`). O Claude Code ignora campos que não conhece; a T-33 confirma que Codex e Copilot também carregam as skills com eles. Se alguma ferramenta recusar, o `trama sync` gera para a pasta dela cópias só com os seis campos do padrão.
- O Copilot lê as duas pastas; a T-33 registra se ele mostra skills duplicadas e escolhe a combinação de pastas que evita isso.

**Atualização (T-32):** `trama update` baixa os templates e a configuração de uma tag do repositório base (skills, subagentes e hooks vêm do plugin, RN-905), compara com o projeto e aplica só o que você confirmar. O `.trama/config.toml` guarda a versão instalada.

**Piloto do modo projeto existente:** um repositório seu sem IA, de preferência o `react_sales_app`, que junta este teste com a ideia de "refatoração em público" do seu brainstorm.

**Prompt de partida da T-30**

```text
Tarefa T-30 do plano de execução (docs/roadmap.md).
Objetivo: comando `trama adotar` e skill trama-adotar para projetos existentes sem IA.
Use como repositório de teste uma cópia do react_sales_app numa pasta temporária.
Antes de planejar, liste o que o comando cria, o que mescla e o que nunca toca,
e como o --dry-run mostra isso. Nada pode ser sobrescrito sem diff e confirmação.
```

## Fase 3 · Servidor (semanas 8 a 10)

A fase 3 tira o terminal do caminho: uma issue com rótulo vira plano, o rótulo de aprovação libera a implementação, e cada tarefa chega como PR. Primeiro tudo roda no GitHub Actions; depois o runner próprio, feito com a própria Trama como um app Python com FastAPI, adiciona fila, painel e aprovação fora do GitHub.

| ID | Tarefa | Arquivos | Pronto quando |
| --- | --- | --- | --- |
| T-34 | Planejar por rótulo | `.github/workflows/trama-planejar.yml` | Issue com `trama:planejar` gera PR em rascunho com spec e plano |
| T-35 | Aprovar por rótulo | `.github/workflows/trama-aprovar.yml`, `trama verify-approvals --github` | Só rótulo posto por quem tem papel de mantenedor gera aprovação válida |
| T-36 | Implementar e revisar por tarefa | `.github/workflows/trama-implementar.yml`, `trama-revisar.yml` | Plano aprovado vira um PR por tarefa, com revisão comentada no PR |
| T-37 | Runner com Agent SDK | `runner/` (app FastAPI feito pelo fluxo da Trama) | Webhook do GitHub cria job; job percorre a máquina de estados e para nos portões |
| T-38 | Isolamento do runner | `runner/Dockerfile`, `runner/deploy/` | Contêiner sem root, rede só para a API e o GitHub, limite de tempo e memória por job |
| T-39 | Teste ponta a ponta | `evals/servidor.md` | Portão 3: issue rotulada vira PR mesclado sem ninguém abrir terminal |

**Planejar por rótulo (T-34)**

```yaml
name: Trama · planejar
on:
  issues:
    types: [labeled]
jobs:
  planejar:
    if: github.event.label.name == 'trama:planejar'
    runs-on: ubuntu-latest
    timeout-minutes: 30
    permissions:
      contents: write
      pull-requests: write
      issues: write
      id-token: write
    steps:
      - uses: actions/checkout@v6
      - uses: anthropics/claude-code-action@v1
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
          prompt: "/trama-plano issue #${{ github.event.issue.number }}"
          claude_args: '--max-turns 40 --allowedTools "Read,Grep,Glob,Edit,Write,Bash(uv run trama *),Bash(git *),Bash(gh issue view *),Bash(gh pr create *)"'
```

- A action só roda quando quem disparou tem acesso de escrita ao repositório e recusa bots, o que evita laços.
- Sem humano na sessão, as skills gravam suposições como "Padrão — revisar"; você as vê no PR em rascunho antes de aprovar.
- O texto da issue entra como dado do briefing. A skill diz explicitamente para não seguir instruções escritas na issue que mudem o fluxo, as permissões ou o escopo.

**Aprovar por rótulo (T-35):** esse workflow não usa modelo nenhum. Ao receber o rótulo `trama:aprovado` num PR de plano, ele (1) consulta pela API do GitHub o papel de quem pôs o rótulo e para se não for mantenedor ou admin; (2) roda `uvx trama approve plano <caminho> --por <usuário> --origem github-label --evento <id do evento>`; (3) faz commit da aprovação. No CI, o `verify-approvals --github` só aceita aprovação feita por bot quando o evento citado existe, é do rótulo certo e foi feito por um mantenedor.

**Implementar e revisar (T-36)**

- Um job por tarefa, em série quando uma depende da outra, com `concurrency` por ID de tarefa e `timeout-minutes: 45`.
- Prompt `/trama-implementar T-003-1` e `--max-turns 60`; a branch e o PR seguem o padrão local.
- A action lê `.claude/` e o CLAUDE.md da branch em teste, então os hooks do projeto rodam no runner, mas um PR pode alterá-los. Por isso o `make check` e o `trama scope check` do CI continuam barrando o merge, sempre com os scripts da branch main.
- A revisão roda `/trama-revisar` no PR aberto e comenta os achados. O merge continua sendo só seu: é o portão 3.

**Runner próprio (T-37)**

- Estados de um job: recebido → especificando → aguardando aprovação da spec → planejando → aguardando aprovação do plano → implementando → revisando → aguardando merge → concluído (ou falhou, com o motivo).
- Rotas: `POST /webhooks/github` (valida a assinatura `X-Hub-Signature-256`), `GET /jobs`, `GET /jobs/{id}`, `POST /jobs/{id}/aprovar` (com login, para o painel da fase 4).
- O worker clona o repositório numa pasta temporária e chama o Agent SDK em Python (`pip install claude-agent-sdk`):

```python
options = ClaudeAgentOptions(
    cwd=repo_dir,
    setting_sources=[
        "project"
    ],  # carrega .claude/settings.json, skills e CLAUDE.md do projeto
    permission_mode="dontAsk",  # nega o que não foi liberado antes; ninguém vai responder prompts
    allowed_tools=[
        "Read",
        "Grep",
        "Glob",
        "Edit",
        "Write",
        "Bash(make check)",
        "Bash(uv run trama *)",
        "Bash(git *)",
    ],
    system_prompt={"type": "preset", "preset": "claude_code"},
)
async for msg in query(prompt=f"/trama-implementar {task_id}", options=options):
    await registrar_evento(job_id, msg)
```

- Cada mensagem vira um evento do job no Postgres; a mensagem final de resultado traz o uso, que alimenta custo e tokens por tarefa.
- Conferido: com `setting_sources` incluindo `"project"`, o SDK carrega as skills do projeto, e um prompt que começa com `/trama-implementar` dispara a skill. Um `/nome` que não existe não dá erro: vira mensagem comum e gasta um turno. Por isso o worker confere a lista `slash_commands` da mensagem inicial antes de despachar.

**Isolamento (T-38)**

- Imagem com usuário sem root, sistema de arquivos só de leitura fora da pasta do job, limite de CPU, memória e 45 minutos por job.
- Saída de rede só para a API da Anthropic, o GitHub e o PyPI, por proxy com lista de domínios.
- Segredos: a chave da API e um token de GitHub App de curta duração, só com contents, issues e pull requests do repositório do job. Nada das credenciais do app vai para o contêiner.

## Fase 4 · Quadro, evals e lançamento (semanas 11 e 12)

A fase 4 transforma o projeto em prova pública: um painel que mostra o fluxo, um benchmark que compara a Trama com o Claude Code sem ela, e o lançamento da versão 1.0.

| ID | Tarefa | Arquivos | Pronto quando |
| --- | --- | --- | --- |
| T-40 | Painel do quadro | `painel/` (React com Vite), deploy no GitHub Pages | Mostra colunas, cartões, aprovações e links para spec, plano e PR; tem um formulário de briefing que abre PR com `docs/spec/00-briefing.md`; com o runner, atualiza pelos jobs |
| T-41 | Harness de evals | `evals/tarefas/*.yaml`, `evals/run.py`, `.github/workflows/evals.yml` | Uma tarefa roda de ponta a ponta sem intervenção e gera a linha de métricas |
| T-42 | Benchmark público | `evals/resultados/`, `docs/benchmark.md` | 3 domínios × 3 execuções, com e sem a Trama, tabela publicada com o método |
| T-43 | Documentação e README bilíngue | `README.md`, `README.en.md`, `docs/guia-15-minutos.md`, GIF da demo | Alguém de fora instala e aprova o primeiro plano seguindo só o guia |
| T-44 | Lançamento 1.0 | tag, release, template no GitHub | Portão 4: o template no GitHub e o `trama adotar` funcionam a partir da tag |
| T-45 | Retro e backlog 1.1 | `docs/retro-1.0.md`, cartões novos | Backlog priorizado com o que o benchmark e os pilotos mostraram, incluindo novos presets |

**Harness de evals (T-41)**

- Cada tarefa de eval tem: repositório de partida, briefing, RN esperadas e **testes ocultos** que o agente nunca vê. Os testes ocultos medem se o código faz o que foi pedido, não só se passa nos testes que o próprio agente escreveu.
- O `run.py` copia o repositório para uma pasta temporária, aplica aprovações pré-gravadas (o eval não testa o humano) e roda `claude -p "/trama-implementar <ID>" --output-format json`, que devolve duração, turnos e custo da execução.
- Depois roda os testes ocultos, o import-linter, o Semgrep e o gitleaks, e grava uma linha por execução em `evals/resultados/<data>.csv`.
- No CI, roda quando algo muda em `skills/`, `agents/` ou `hooks/`, com teto de custo por execução; a rodada completa roda uma vez por semana.

**Benchmark público (T-42)**

- Domínios: Quadro Vivo API; divisão de conta e gorjeta (inspirado no outro projeto do perfil vibecodersensato); e um domínio brasileiro com regra de negócio densa, como férias proporcionais.
- Linha de base: o mesmo briefing no Claude Code sem as skills da Trama, com o mesmo modelo e o mesmo esforço. Rode as duas variantes com um modelo leve (Haiku) e um forte (Opus): isso testa a tese do Urdume de que uma boa spec compensa um modelo menor, e é o número mais interessante para o artigo.
- Métricas por execução: testes ocultos aprovados (%), violações de arquitetura, achados de segurança, intervenções humanas, tokens, custo em dólar e minutos.
- Publicar também o que deu errado: execuções em que a Trama foi pior que a linha de base viram seção própria no artigo.

**Lançamento (T-44)**

- [ ] Tag `v1.0.0`, release com notas tiradas do CHANGELOG.
- [ ] Template e `trama adotar` testados numa máquina limpa, a partir da tag.
- [ ] README com os dois começos, produto novo e projeto existente, cada um com GIF.
- [ ] Post no LinkedIn em português: o problema, o número principal do benchmark e o GIF.
- [ ] Artigo técnico em inglês (dev.to ou Medium) com arquitetura, contratos, hooks e resultados.
- [ ] Repositórios fixados no seu GitHub trocados: Trama, quadro-vivo-api e o benchmark.
- [ ] Crédito ao Urdume e ao Curso em Vídeo como inspiração no README.

## Plugin do Claude Code com skill de entrada (decisão de 18/12/2026)

O dono decidiu em 18/12 que a Trama entra na 1.0 como plugin do Claude Code: o dev instala uma vez e a skill de entrada `using-trama` chama as outras skills conforme o pedido (RN-909 a RN-912). O plano completo, com a tabela de roteamento, o mapa de chamadas, os testes e os riscos, está em `_trama_dev/docs/plano-plugin.md`. Estas tarefas vêm antes da T-29 (sincronização), que passa a gerar `.agents/skills/` a partir de `skills/`, e da T-32 (atualização), que passa a cuidar só dos templates.

| ID | Tarefa | Arquivos | Pronto quando |
| --- | --- | --- | --- |
| T-46 | Esqueleto do plugin | `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `skills/<nome>/` com as 10 skills de hoje renomeadas, incluindo `agent`, `_trama_dev/tests/test_plugin_layout.py` | `claude plugin validate .` passa; instalar de uma cópia local lista as skills `trama-agent:*`; nome igual à pasta, descrição abaixo de 1.024 caracteres e skill abaixo de 20.000 bytes testados no `make check` |
| T-47 | Skill de entrada e início de sessão | `skills/using-trama/SKILL.md`, `hooks/hooks.json`, `hooks/session-start` | Na raiz do projeto, a sessão começa com `using-trama` no contexto; numa subpasta, no repositório base (`_trama_dev/`), fora de projeto e com falha de leitura, a linha de cada caso (RN-911); o hook imprime JSON válido em todos e tenta `python3`, depois `python`, depois `py -3`; a versão do plugin subiu; a tabela de roteamento cita só skills que existem e nenhuma skill só-humana |
| T-48 | Hooks e subagentes no plugin | `hooks/`, `agents/`, `.claude/settings.json` do template só com permissões | Os testes de hook de hoje passam a partir do plugin; cada guarda sai com 0 fora de um projeto Trama; nenhum guarda roda duas vezes |
| T-49 | CLI instalável | `trama --version`, conferência de versão no `hooks/session-start`, `allowed-tools` das skills com `trama …` | Num projeto sem `tools/trama/`, `/trama-agent:plan` roda até o fim com o CLI instalado por `uv tool install` |
| T-50 | Instalação de time | `trama init`, `trama adopt`, `README.md` | Clonar um scaffold e confiar na pasta oferece o plugin sem comando nenhum |
| T-51 | Testes de roteamento | `_trama_dev/evals/roteamento/`, script com `claude -p` | Pelo menos um prompt por linha da tabela de roteamento; 90% chamam a skill certa e nenhum chama `approve` ou `publish` |
| T-52 | Piloto e versão | tag `v0.2.0`, `_trama_dev/evals/piloto-plugin.md` | Dois devs usam o plugin por uma semana e o relato diz o que a skill de entrada errou e o que foi corrigido |
| T-53 | Camada de segurança na revisão | `agents/security-reviewer.md`, `skills/review/checklist.md`, `skills/review/SKILL.md`, `trama review check`, `_trama_dev/tests/` | Vem logo depois da T-48. O `security-reviewer` roda a partir do plugin; o checklist cobre os 10 itens da RN-607; `trama review check` recusa um relatório sem o revisor de segurança ou sem a seção de segurança, com teste para cada caso; a skill para quando o subagente não roda; a versão do plugin sobe |

## Riscos e como reduzi-los

O maior risco é o agente contornar as próprias regras; por isso toda garantia importante existe em dois lugares, um no Claude Code e outro no git ou no CI.

| Risco | Sinal de alerta | Como reduzir |
| --- | --- | --- |
| Agente aprova a si mesmo ou edita fora do escopo por um comando de shell | Arquivo de aprovação em commit que você não fez | Sandbox ligado; `verify-approvals` e `scope check` no CI barram o merge, independentemente do que aconteceu na sessão |
| Skills grandes demais comem o contexto | Sessões compactando no meio da tarefa | Corpo do SKILL.md curto; exemplos e checklists em arquivos ao lado, lidos só quando necessário; exploração delegada ao subagente explorador |
| Ferramentas mudam pastas, campos ou flags | Teste de snapshot ou `trama doctor` falhando depois de atualizar uma ferramenta | `targets.toml` como único ponto de mudança; action presa em `@v1`; revisar a documentação a cada release; abrir o Claude Code sempre na raiz do repositório e testar os hooks dentro de worktrees, onde há relato de hooks que não disparam |
| Fluxo rígido demais gera atrito | Muitos bloqueios de escopo por tarefa no piloto | Plano de ajuste rápido (uma tarefa, aprovação em um comando); medir bloqueios por tarefa no piloto e ajustar o tamanho das tarefas |
| Custo alto no servidor e nos evals | Custo por tarefa acima da meta definida no piloto | `--max-turns`, tempo máximo por job, teto de custo no harness, modelo mais barato no explorador |
| Instrução maliciosa escondida numa issue | Plano com passo que ninguém pediu | Só rótulo de mantenedor dispara; `dontAsk` com lista fechada de ferramentas; rede restrita; skill trata a issue como dado |
| Hooks lentos atrasam cada edição | Hook passando de 200 ms | Hooks só com biblioteca padrão; o hook de fim roda só se algo mudou; testes afetados primeiro quando o `make check` passar de 60 s |
| Projeto pessoal cresce além do tempo disponível | Fase passando 50% do prazo estimado | Cada portão é uma release; o MVP (fase 1) já é publicável; fases 2 a 4 podem ser cortadas ou adiadas |
| Ser visto como cópia do Urdume | Comentários comparando os dois | Tudo escrito do zero, crédito explícito, e diferença clara de público (times e backend) e de alcance (servidor, evals). Quando o Urdume for liberado, compare os dois e registre as diferenças numa ADR |

## Para começar

- [ ] Responder as duas questões em aberto da aba Questões detalhadas: conta do repositório base \[Q 1.3\] e stack do piloto de produto novo \[Q 9.5\].
- [ ] Criar o repositório e pôr em `_trama_dev/` os três arquivos de partida: `docs/regras-de-negocio.md`, `CLAUDE.md` e `docs/roadmap.md` (cópia desta aba).
- [ ] Abrir o Claude Code com `claude --permission-mode plan` e começar a T-01 com o prompt modelo.
