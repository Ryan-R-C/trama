# Progresso da execução

Estado do plano de execução (`_trama_dev/docs/roadmap.md`) por fase. Este arquivo é a memória entre sessões e máquinas (RN-201): leia-o antes de começar uma tarefa e atualize-o no fim de cada uma.

Atualizado em 18/12/2026, a partir da `main` em `8699ab0` e de uma revisão contra `regras-de-negocio.md` e `_trama_dev/CLAUDE.md`.

## Como ler

- **Tarefa** é a linha do roadmap. Vários PRs recentes usaram números de tarefa (T-24 a T-30) para trabalhos que não são as tarefas desses números no roadmap; a tabela da fase 2 diz o que foi feito de fato.
- **Feito** só quando o critério "Pronto quando" do roadmap foi verificado. **Parcial** quando existe código, mas o critério não está atendido ou diverge da especificação.

## Estado da `main`

- **CI verde desde o PR 19.** A partir do PR 18, sete merges seguidos deixaram a `main` vermelha (ruff, formato e mypy); o PR 19 corrigiu e declarou o `psutil`, que o `trama agent wait` usava sem estar nas dependências.
- **A `main` recusa merge com CI vermelho desde 18/12.** O ruleset "Proteger branch principal" exige PR e o check `check` do workflow `Trama · Check`.

## Fase 0 · Fundação

| Tarefa                     | Estado  | Observação                                                                                                                                                                                            |
| -------------------------- | ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| T-01 Esqueleto             | Feito   | PR 1                                                                                                                                                                                                  |
| T-02 Regras para agentes   | Feito   | PR 2                                                                                                                                                                                                  |
| T-03 Permissões e sandbox  | Parcial | PR 3 mesclado; o teste manual (push pede confirmação, `.env` negado, `/sandbox` ativo) nunca foi registrado                                                                                           |
| T-04 Checagens locais      | Parcial | A versão revisada (commit `800dad9`, branch `fase-0-progresso`) nunca foi mesclada. A `main` tem outro `Makefile`, sem `.pre-commit-config.yaml` e sem `pre-commit` nas dependências |
| T-05 CI e proteção da main | Parcial | `check.yml` existe e é exigido pela proteção da `main` desde 18/12, mas repete os comandos em vez de chamar `make check`                                                                    |

## Fase 1 · Núcleo (T-06 a T-19)

Código existe para contratos, templates, skills, `plan`, `approve`, `board` e os quatro hooks (PRs 4 e 5). Divergências da especificação encontradas na revisão:

- **Contrato `Approval` (seção 4 da spec):** o código usa `type`, `at`, `origin`, valores em minúsculas (`plan`, `local`) e não tem `event_id`; a spec define `kind`, `approved_at`, `source`, `SPEC | PLAN | PR`, `LOCAL | GITHUB_LABEL | RUNNER` e `event_id`. O código ainda tem o campo `task` para aprovar só uma tarefa, o que a RN-506 proíbe.
- **Skills chamam o CLI de um jeito que não funciona:** `uv run trama …` na raiz falha (`Failed to spawn: trama`), porque o pacote está em `tools/trama/`. Isso inclui `trama-aprovar`, então o portão de aprovação pela skill não funciona. O PR 13, que corrigia isso, foi fechado sem merge.
- **Lugar e nomes das skills e subagentes:** skills em `tools/trama/src/trama/skills/` com nomes em português (`trama-aprovar`); a RN-901, mudada em 18/12/2026, manda uma única fonte em `skills/` na raiz, a pasta de skills do plugin (RN-909), com `.agents/skills/` gerada por `trama sync` para o Codex e o Copilot; os nomes finais são em inglês (RN-105). Subagentes estão em `.trama/agents/`, não em `.claude/agents/`.
- **`trama init` gera código de app:** escreve um esqueleto fastapi-mvc e cria um plano sem aprovação `SPEC`. Contraria a RN-103, a RN-904 ("NÃO DEVE gerar código de app") e a RN-401.
- **Aprovação de teste dentro do template:** `.trama/approvals/plan-doc-2026-12-15.json` aponta para uma pasta temporária do pytest no Windows. O template deve ter `.trama/approvals/` vazio (RN-904). Pela RN-509 um agente não pode apagá-lo: a remoção tem de ser sua.
- **Outros:** CLI em Click, não em Typer (Stack do `_trama_dev/CLAUDE.md`); `cli.py.bak` e `SKILL.md.bak` versionados; `.trama/segredos.txt` em vez de `.trama/secrets.txt` (RN-703); camada `core` ausente (módulos soltos em `trama/`); o PR 4 reformatou um bloco de exemplo dentro do `roadmap.md`.

## Fase 2 em diante

Nenhuma tarefa do roadmap a partir da T-20 foi feita como descrita. Os PRs com esses números entregaram outra coisa:

| PR        | Rotulado como                                       | No roadmap essa tarefa é                                                                                   |
| --------- | --------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| 8, 11     | T-21, T-22, T-23: `task`, `implement`, `review`     | T-22 e T-23 se aproximam (skills `trama-implementar` e `trama-revisar`); não verificadas contra o critério |
| 7, 12, 18 | T-24: comando `trama agent` para agentes Hermes     | T-24 é a skill `trama-teste-guiado`                                                                        |
| 9         | T-25: projetos para agrupar chats                   | T-25 é a skill `trama-publicar`                                                                            |
| 14        | T-28: tirar referências ao Bootstrap                | T-28 é o repositório base como template                                                                    |
| 15        | T-29: mapa de comandos e skill `trama-orquestrador` | T-29 é pastas por ferramenta e `trama sync`                                                                |
| 16        | T-30: README                                        | T-30 é a skill `trama-adotar` e `trama adotar`                                                             |

O comando `trama agent` (Hermes) e o `trama project` (chats) não existem na especificação. O PR 15 foi mesclado na branch do PR 14 depois de ela já ter entrado na `main`.

## Pendências e decisões abertas

1. **Escolher o rumo das divergências da fase 1:** alinhar o código à especificação, ou mudar a especificação primeiro (regra 10 do `_trama_dev/CLAUDE.md`).
2. **Apagar a aprovação de teste** em `.trama/approvals/` (só um humano pode fazer, RN-509).
3. **T-04:** reaproveitar `800dad9` (pre-commit e `.importlinter`) ou fechar a tarefa com o `Makefile` atual.
4. **RN-904, o que o scaffold guarda:** `README.md`, `CHANGELOG.md` e `Makefile` ficam na raiz, que todo scaffold copia; a RN-904 não diz o que o `trama-init` faz com eles.
5. **Teste manual da T-03**, numa máquina local.
6. **RN-509 depende da RN-507.** `TRAMA_AGENT` é uma camada que um agente comum respeita: um agente pode apagar a variável ou escrever um JSON de aprovação à mão, e `verify-approvals` só confere hash e autor bot. A garantia vem da RN-507 (`event_id` e workflow de rótulo), que não existe ainda. O hook `secrets_guard` também não bloqueia escrita em `.trama/approvals/` pelo Bash (RN-703).
7. **Empilhamento do #26:** ele depende do #22; depois do merge do #22, a base muda para a `main`.

Decididas pelo dono em 18/12:

- **`trama agent` fica congelado:** nenhuma mudança além das travas da RN-509 até entrar na especificação como tarefa própria.
- **`trama project` sai do código.**
- **Correções em PRs independentes, saindo da `main`**, um assunto por PR, sem empilhar.
- **Exceção aceita:** o #30 (T-47) fica empilhado no #29 (T-46), porque depende dele.

## Requisitos da máquina local

- `uv` e Python 3.12.
- `gitleaks` no PATH (o `make check` falha sem ele). Exemplo com Go: `go install github.com/zricethezav/gitleaks/v8@v8.30.1`.
- Sandbox do Claude Code: no Linux e no WSL2, `bubblewrap` e `socat`. Com `failIfUnavailable: true`, o Claude Code se recusa a abrir o projeto sem eles. No Windows nativo o sandbox não roda.
