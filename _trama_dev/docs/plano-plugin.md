# Plano: a Trama como plugin do Claude Code, com uma skill de entrada

Data: 18/12/2026. Pedido do dono em 18/12: o dev instala a Trama uma vez e trabalha normalmente. Uma skill de entrada carrega no começo da sessão e chama as outras skills da Trama conforme a tarefa, como o Superpowers faz.

## 1. Onde estamos

- **Skills:** são 10, em `tools/trama/src/trama/skills/<nome>/SKILL.md`: entrevista, regras, arquitetura, plano, quadro, aprovar, implementar, revisar, orquestrador e agente. Implementar e revisar ganham a versão em Markdown no PR #26.
- **Nenhuma skill chega ao Claude Code hoje.** Não existe `.claude/skills/` nem `.agents/skills/` no repositório (RN-901 ainda não foi feita, é a T-29). Quem abre o Claude Code no scaffold não vê nenhuma skill da Trama.
- **Coordenação:** cada skill é chamada à mão. O `trama-orquestrador` roda o fluxo inteiro quando alguém pede, mas nada decide sozinho qual skill cabe no pedido do dev.
- **Hooks e permissões:** os hooks (`scope_guard`, `secrets_guard`, `final_check`, `formatter`, `validate_board_transition`) estão em `.trama/hooks/`. São ligados pelo `.claude/settings.json` do próprio scaffold.
- **Subagentes:** ficam em `.trama/agents/` (explorador, planejador, implementador, revisores), fora da pasta que o Claude Code lê.
- **Spec:** a RN-107 deixa o plugin do Claude Code fora da 1.0, e a RN-901 põe a fonte das skills em `.agents/skills/`. Pela regra 10 do `_trama_dev/CLAUDE.md`, a spec muda primeiro (etapa 0).

## 2. Como o Superpowers faz (conferido no código do plugin, versão 7.1.0)

- **Manifesto:** `.claude-plugin/plugin.json` com nome, versão, autor e licença. Na mesma pasta fica um `marketplace.json` que publica o próprio repositório como marketplace (`"source": "./"`).
- **Hook de início de sessão:** `hooks/hooks.json` liga um `SessionStart` com matcher `startup|clear|compact`. O script `hooks/session-start` lê `skills/using-superpowers/SKILL.md` e devolve o texto em `hookSpecificOutput.additionalContext`. Assim a skill de entrada está no contexto desde a primeira mensagem e volta depois de `/clear` e da compactação.
- **Skill de entrada:** `using-superpowers`, com cerca de 490 palavras. Ela não faz trabalho nenhum: manda checar as skills antes de qualquer resposta, põe as skills de processo antes das de execução e lista os pensamentos que indicam que o agente está pulando a skill.
- **Skills:** uma pasta por skill em `skills/`, chamadas no Claude Code como `superpowers:<nome>`.
- **Testes:**
  - `tests/skill-size` limita cada skill a menos de 20.000 bytes;
  - `tests/skill-layout` recusa arquivos de desenvolvimento dentro das skills;
  - `tests/explicit-skill-requests` roda o Claude Code sem interface, com prompts reais, e confere se a skill certa foi chamada.
- **Instalação:** `/plugin marketplace add obra/superpowers-marketplace` e depois `/plugin install superpowers@superpowers-marketplace`.

## 3. Como fica a Trama

### 3.1 Formato

O repositório `Ryan-R-C/trama`, que é público, passa a ser também o plugin e o marketplace:

```text
.claude-plugin/
  plugin.json            # name: "trama-agent", versão igual à do pacote tools/trama
  marketplace.json       # marketplace "trama" com o plugin "trama-agent" em "./"
skills/
  using-trama/SKILL.md   # skill de entrada (nova)
  interview/  rules/  architecture/  plan/  board/
  approve/  implement/  review/  orchestrate/
  publish/  guided-test/  adopt/  init/   # as que a spec ainda prevê
agents/                  # subagentes, vindos de .trama/agents/
hooks/
  hooks.json             # SessionStart + os guardas de hoje
  session-start          # injeta using-trama (stdlib, sem pacote trama)
  scope_guard.py  secrets_guard.py  final_check.py  ...
tools/trama/             # CLI, sem mudança de lugar
```

- **Nomes:** no Claude Code as skills ficam com o prefixo do plugin, como `/trama-agent:plan` e `/trama-agent:implement`. As pastas usam os nomes finais em inglês que a spec já fechou, sem o prefixo `trama-`, para não virar `trama-agent:trama-plan`.
- **Codex e Copilot:** `trama sync` (T-29) passa a gerar `.agents/skills/` a partir de `skills/` do plugin. A fonte única muda de lugar, mas a portabilidade da RN-901 continua.
- **Scaffold:** o repositório do produto continua guardando o que é dele: `.trama/` (config, quadro, aprovações), `docs/` e `app/`. Skills, subagentes e hooks deixam de ser copiados para cada scaffold e vêm do plugin. Isso também resolve boa parte da T-32 (atualização), porque atualizar o plugin atualiza todos os projetos.

### 3.2 A skill de entrada `using-trama`

A pasta do projeto é a pasta da sessão ou a ancestral mais próxima que tem `.trama/`. O hook `SessionStart` decide o que injetar a partir dela:

- **Raiz de um projeto Trama:** a skill inteira.
- **Subpasta de um projeto Trama, como `app/`:** uma linha pedindo para abrir a sessão na raiz, onde os caminhos da skill fazem sentido.
- **O repositório da Trama, que tem `.trama/` e `_trama_dev/`:** uma linha mandando seguir `_trama_dev/CLAUDE.md`. Ali o roteamento de produto escreveria a spec na raiz do template, o que a RN-206 proíbe.
- **Fora de qualquer projeto Trama:** uma linha só, dizendo que a Trama está instalada e, quando existirem, que `/trama-agent:init` ou `/trama-agent:adopt` começam um projeto. Assim o plugin não pesa em repositórios que não usam a Trama.
- **Falha ao ler a skill:** uma linha que diz isso e manda carregar `trama-agent:using-trama` pelo Skill tool, em vez de dizer que a pasta não é um projeto Trama.

Conteúdo, com no máximo cerca de 600 palavras e sem fazer trabalho nenhum:

1. **Regra de ouro:** antes de responder a um pedido de produto (ideia, funcionalidade, bug, revisão, publicação), ler o estado nos arquivos e chamar a skill da etapa. Pelo menos estes:
   - `uv run --project tools/trama trama approvals status spec|plan|pr` (ou `trama` instalado);
   - `docs/spec/`;
   - `docs/plans/`;
   - `.trama/board.json`.
2. **Tabela de roteamento:**

| Situação nos arquivos ou no pedido | Skill |
| --- | --- |
| Ideia ou tarefa nova sem `docs/spec/00-briefing.md` | `trama-agent:interview` |
| Briefing sem `02-rules.md`, ou regra nova pedida | `trama-agent:rules` |
| Regras prontas sem ADR de arquitetura | `trama-agent:architecture` |
| Spec sem aprovação válida | parar: o humano digita `/trama-agent:approve spec` |
| Spec aprovada sem plano, ou mudança de escopo | `trama-agent:plan` |
| Plano sem aprovação válida | parar: o humano digita `/trama-agent:approve plan` |
| Cartão em Approved ou In Progress | `trama-agent:implement <ID> <plano>` |
| Branch de tarefa com commits e sem `docs/reviews/<ID>.md` | `trama-agent:review <ID> <plano>` |
| `trama review check <ID>` verde | dizer ao humano para digitar `/trama-agent:publish <ID>` |
| "Mostra o quadro", "move o cartão" | `trama-agent:board` |
| "Roda tudo", "continua de onde parou" | `trama-agent:orchestrate` |
| Repositório existente sem `.trama/` | `trama-agent:adopt` |

3. **Portões:** `approve`, `publish` e `guided-test` têm `disable-model-invocation: true` e o agente nunca os chama (RN-509, RN-609). A skill de entrada só diz ao humano o comando exato a digitar.
4. **Sinais de que o agente está pulando a Trama**, no mesmo formato do Superpowers. Por exemplo:
   - "é só uma mudança pequena, edito direto em app/";
   - "a spec está óbvia, vou planejar sem aprovação";
   - "o teste vem depois".
5. **Pedido do dev vence:** se o dev disser para não usar a Trama numa tarefa, a skill obedece, mas os hooks de escopo e segredo continuam valendo.

### 3.3 Mapa de chamadas entre skills

```mermaid
flowchart LR
  U[using-trama] --> I[interview] --> R[rules] --> A[architecture]
  A --> G1{{/trama-agent:approve spec}} --> P[plan] --> G2{{/trama-agent:approve plan}}
  G2 --> IM[implement] --> RV[review] --> G3{{/trama-agent:publish}}
  RV -- bloqueia --> IM
  U --> B[board]
  U --> O[orchestrate]
  O -.-> I & R & A & P & IM & RV
  IM -.-> AG1[agente implementador]
  RV -.-> AG2[revisor-arquitetura] & AG3[revisor-seguranca]
```

- **Portões:** os losangos são portões humanos. Nenhuma skill invoca outra através deles.
- **Quem chama outra skill:** só `using-trama` e `orchestrate`. As demais terminam sugerindo a próxima, como `trama-implementar` já faz com `/trama-revisar`. Assim cada skill continua testável sozinha.
- **Chamada pelo modelo:** `implement` e `review` perdem `disable-model-invocation`, porque não fazem push nem aprovam. É o que deixa a skill de entrada chamá-las. `approve`, `publish` e `guided-test` continuam só para humanos.

### 3.4 O CLI dentro do plugin

As skills hoje chamam `uv run --project tools/trama trama …`, que só funciona dentro do repositório base. Num produto instalado pelo plugin:

- O dev instala o CLI uma vez com `uv tool install "git+https://github.com/Ryan-R-C/trama@vX.Y.Z#subdirectory=tools/trama"`. O hook `SessionStart` confere se `trama --version` bate com a versão do plugin. Se não bater, diz o comando que resolve, em vez de deixar a skill falhar no meio.
- As skills passam a chamar `trama …`. No repositório base, o `make` de desenvolvimento põe o CLI local no PATH com `uv tool install --editable tools/trama`.
- `allowed-tools` das skills troca os dois prefixos de hoje por `Bash(trama <subcomando> *)`. O teste RN-509 do #22 continua garantindo que só `approve` libera `trama approve`.

### 3.5 Instalação para o dev

**Uma vez por máquina:**

```text
/plugin marketplace add Ryan-R-C/trama
/plugin install trama-agent@trama
```

**Num time, sem comando nenhum:** o `.claude/settings.json` do scaffold declara `extraKnownMarketplaces` com o repositório da Trama e `enabledPlugins` com `trama-agent@trama`. Ao abrir o projeto e confiar na pasta, o Claude Code oferece instalar o plugin. `trama init` e `trama adopt` já gravam essas duas chaves.

**Versões:**

- **Subir a versão a cada mudança no plugin.** O Claude Code guarda o plugin em cache pela versão (`~/.claude/plugins/cache/trama/trama-agent/<versão>/`) e só atualiza um plugin instalado quando ela muda. Sem isso, `claude plugin update` responde "already at the latest version" e os projetos não recebem a mudança. Como a versão do plugin é a do `pyproject.toml`, as duas sobem juntas.
- **`"source": "./"` não fixa tag.** Ele segue o ref de onde o marketplace foi adicionado, hoje `main`. Para fixar uma tag estável, a entrada do `marketplace.json` usa uma fonte git com `ref`, ou o fixo fica num marketplace separado. A versão de desenvolvimento pode ficar num marketplace `trama-dev` apontando para `main`, como o Superpowers separa `superpowers-dev`.

### 3.6 Hooks

- **Um lugar só:** os guardas saem do `.claude/settings.json` do scaffold e vão para `hooks/hooks.json` do plugin, com `${CLAUDE_PLUGIN_ROOT}`. Ficar nos dois lugares rodaria cada guarda duas vezes.
- **Pasta do projeto e guardas:** cada guarda continua só com a biblioteca padrão (RN-701) e acha a pasta do projeto como o `SessionStart`, subindo até a ancestral mais próxima com `.trama/`. Só quando nenhuma tem `.trama/` ele sai com 0 sem fazer nada, para o plugin não bloquear outros repositórios. Numa subpasta como `app/`, e em qualquer lugar dentro de um projeto Trama, continua falhando fechado (RN-706).
- **Windows:** o Claude Code roda hooks pelo Git Bash, onde `python3` costuma faltar ou ser o atalho da Microsoft Store. Os comandos tentam `python3`, depois `python`, depois `py -3`. Falta testar num Windows de verdade.
- **Guardas portáteis:** o pre-commit e o CI (RN-708) não mudam, porque não dependem do Claude Code.

## 4. Etapas em ordem

| Etapa | O que entra | Pronto quando |
| --- | --- | --- |
| E0 · Spec e instruções | RN-107 e RN-901 revistas, RN-909 a RN-912 novas; RN-905 ajustada, linhas T-46 a T-52 no roadmap, `_trama_dev/CLAUDE.md` apontando para este plano | Spec e roadmap descrevem o plugin; uma sessão nova do Claude Code no repositório sabe que a próxima tarefa é a primeira linha T-46 a T-52 cujo PR não foi mergeado |
| E1 · Esqueleto do plugin (T-46) | `.claude-plugin/plugin.json` e `marketplace.json`, `skills/` com as 10 skills atuais renomeadas, incluindo `agent`, teste de layout | `claude plugin validate .` passa; `/plugin install` de uma cópia local lista `trama-agent:*`; testes de layout no `make check` |
| E2 · Skill de entrada (T-47) | `skills/using-trama/`, `hooks/session-start`, `hooks/hooks.json` com SessionStart | Na raiz de um projeto, a sessão começa com a skill no contexto; numa subpasta, no repositório da Trama e fora de projeto, a linha certa de cada caso; teste do JSON do hook; versão do plugin subida |
| E3 · Hooks e subagentes no plugin (T-48) | guardas em `hooks/`, `agents/` vindo de `.trama/agents/`, settings do scaffold só com permissões | Mesmos testes de hook de hoje passando a partir do plugin; guarda sai com 0 fora de projeto Trama |
| E4 · CLI instalável (T-49) | `trama --version`, conferência de versão no SessionStart, skills chamando `trama …` | Num projeto sem `tools/trama/`, `/trama-agent:plan` roda até o fim com o CLI instalado por `uv tool install` |
| E5 · Instalação de time (T-50) | `trama init` e `trama adopt` gravam `extraKnownMarketplaces` e `enabledPlugins`; README com os dois caminhos | Clonar um scaffold e confiar na pasta oferece o plugin sem comando |
| E6 · Testes de roteamento (T-51) | `_trama_dev/evals/roteamento/` com prompts reais e o esperado de cada um, rodados com `claude -p` | Pelo menos 12 prompts (um por linha da tabela 3.2), 90% chamando a skill certa; nenhum chamando `approve` ou `publish` |
| E7 · Piloto e versão (T-52) | tag `v0.2.0`, dois devs usando no dia a dia por uma semana, ajustes da skill de entrada | Relato do piloto em `_trama_dev/evals/piloto-plugin.md` com o que a skill errou e o que foi corrigido |

### Testes que entram com cada etapa

**Estáticos, no `make check` e em `_trama_dev/tests`:**

- cada `skills/<pasta>/SKILL.md` tem `name` igual à pasta;
- cada descrição começa dizendo o que a skill faz e quando usar, com menos de 1.024 caracteres;
- cada skill tem menos de 20.000 bytes;
- a tabela da `using-trama` cita só skills que existem;
- nenhuma skill só-humana aparece como chamada pelo modelo;
- `plugin.json` e `marketplace.json` têm os campos obrigatórios e a mesma versão do `pyproject.toml`;
- `hooks.json` só aponta para arquivos que existem;
- o `session-start` imprime JSON válido nos dois casos, com e sem `.trama/`.

**De comportamento, na E6:** é o mesmo modelo do `tests/explicit-skill-requests` do Superpowers. Cada prompt roda em `HOME` isolado, e o teste lê o registro da sessão para ver qual skill foi chamada. Roda à mão e numa ação semanal com a chave da API, fora do CI de PR, porque custa tokens.

## 5. Riscos

- **Contexto em toda sessão:** a skill de entrada entra em toda sessão de projeto Trama. Ela fica curta e só com roteamento, e o detalhe continua nas skills chamadas.
- **Chamar demais:** o agente pode chamar uma skill para uma pergunta simples. A skill de entrada tem a linha "pergunta que não muda arquivo não precisa de skill", e a E6 mede isso.
- **Hooks duplicados durante a migração:** a E3 remove os hooks do settings do scaffold no mesmo PR que os põe no plugin.
- **Versão do CLI diferente da do plugin:** o `SessionStart` confere e avisa (E4).
- **RN-107:** a decisão de trazer o plugin para a 1.0 muda o escopo. A E0 registra o porquê na spec.

## 6. Decisões do dono (18/12)

1. **Nome do plugin:** `trama-agent`, no marketplace `trama`. A instalação fica `/plugin install trama-agent@trama`, e as skills aparecem como `trama-agent:<nome>`.
2. **A skill `trama-agente`:** entra no plugin, como `skills/agent/` (`trama-agent:agent`), mesmo com o Hermes congelado.
3. **O CLI no PATH ou via `uvx`:** ainda em aberto. A sugestão é `uv tool install`, porque o `uvx` resolve o pacote a cada chamada (ele guarda os ambientes em cache, mas confere a resolução toda vez) e deixa as skills mais lentas. Decidir até a T-49.
