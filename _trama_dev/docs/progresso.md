# Progresso da execução

Estado do plano de execução (`_trama_dev/docs/roadmap.md`) por fase. Este arquivo é a memória entre sessões e máquinas (RN-201): leia-o antes de começar uma tarefa e atualize-o no fim de cada uma.

Atualizado em 24/12/2026, a partir da `main` em `09e56ce` (merge do PR 57) e do GitHub; a revisão contra `regras-de-negocio.md` e `_trama_dev/CLAUDE.md` é a de 23/12.

## Como ler

- **Tarefa** é a linha do roadmap. Vários PRs recentes usaram números de tarefa (T-24 a T-30) para trabalhos que não são as tarefas desses números no roadmap; a tabela da fase 2 diz o que foi feito de fato.
- **Feito** só quando o critério "Pronto quando" do roadmap foi verificado. **Parcial** quando existe código, mas o critério não está atendido ou diverge da especificação.

## Estado da `main`

- **CI verde desde o PR 19.** A partir do PR 18, sete merges seguidos deixaram a `main` vermelha (ruff, formato e mypy); o PR 19 corrigiu e declarou o `psutil`, que o `trama agent wait` usava sem estar nas dependências. Em `09e56ce`, o workflow `Trama · Check` passou. Aberto em 24/12: o PR 59 (T-49), que leva também a mudança do PR 58.
- **A `main` recusa merge com CI vermelho desde 18/12.** O ruleset "Proteger branch principal" exige PR e o check `check` do workflow `Trama · Check`. O PR 31 faz esse check rodar `make check`.
- **Nenhuma tag de release existe ainda** (`gh api repos/Ryan-R-C/trama/tags` vazio em 24/12).

## Fase 0 · Fundação

| Tarefa                     | Estado  | Observação                                                                                                                                                                                            |
| -------------------------- | ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| T-01 Esqueleto             | Feito   | PR 1                                                                                                                                                                                                  |
| T-02 Regras para agentes   | Feito   | PR 2                                                                                                                                                                                                  |
| T-03 Permissões e sandbox  | Parcial | PR 3 mesclado; o teste manual (push pede confirmação, `.env` negado, `/sandbox` ativo) nunca foi registrado                                                                                           |
| T-04 Checagens locais      | Parcial | A versão revisada (commit `800dad9`, branch `fase-0-progresso`) nunca foi mesclada. A `main` tem outro `Makefile`, sem `.pre-commit-config.yaml` e sem `pre-commit` nas dependências |
| T-05 CI e proteção da main | Feito   | PR 31: `check.yml` chama `make check`, o gitleaks do CI vê o histórico todo, e a proteção da `main` exige o check `check` desde 18/12 |

## Fase 1 · Núcleo (T-06 a T-19)

Código existe para contratos, templates, skills, `plan`, `approve`, `board` e os quatro hooks (PRs 4 e 5). Divergências da especificação encontradas na revisão de 18/12 e o que aconteceu com cada uma:

- **Contrato `Approval` (seção 4 da spec): aberto.** O código usa `type`, `at`, `origin`, valores em minúsculas (`plan`, `local`) e não tem `event_id`; a spec define `kind`, `approved_at`, `source`, `SPEC | PLAN | PR`, `LOCAL | GITHUB_LABEL | RUNNER` e `event_id`. O campo `task` continua em `tools/trama/src/trama/contracts/approval.py` para aprovar só uma tarefa, o que a RN-506 proíbe.
- **Skills chamam o CLI de um jeito que não funciona: resolvido (PR 25).** As skills usam `uv run --project tools/trama trama …`. O PR 13, que tentava isso, foi fechado sem merge. O portão de aprovação deixou de ser uma skill: o humano digita o comando no próprio terminal (PR 33; RN-503, RN-509).
- **Lugar e nomes das skills e subagentes: resolvido.** As skills estão em `skills/` (T-46, PR 29) e os subagentes e os guardas vêm do plugin, em `agents/` e `hooks/` (T-48, PR 35), com os nomes finais em inglês.
- **`trama init` gera código de app: resolvido (PR 32).** Não escreve mais esqueleto fastapi-mvc nem plano sem aprovação (RN-103, RN-904, RN-401).
- **Aprovação de teste dentro do template: aberto.** `.trama/approvals/plan-doc-2026-12-15.json` continua versionado e aponta para uma pasta temporária do pytest no Windows. O template deve ter `.trama/approvals/` vazio (RN-904). Pela RN-509 um agente não pode apagá-lo: a remoção tem de ser sua.
- **Outros:**
  - CLI em Click, não em Typer: **aberto**. O código usa `click` (`tools/trama/pyproject.toml`); o Stack do `_trama_dev/CLAUDE.md` diz Typer.
  - `cli.py.bak` e `SKILL.md.bak` versionados: **resolvido (PR 39)**. Nenhum arquivo `.bak` ou `.orig` está versionado.
  - `.trama/segredos.txt` em vez de `.trama/secrets.txt` (RN-703): **parcial**. `hooks/secrets_guard.py` lê `.trama/secrets.txt`, mas o template ainda versiona `.trama/segredos.txt`, que nenhum código lê, e o docstring de `_trama_dev/tests/test_secrets_hook.py` ainda cita `segredos.txt`.
  - Camada `core` ausente (módulos soltos em `trama/`): **aberto**. Não há pasta `core/` em `tools/trama/src/trama/`.
  - O PR 4 reformatou um bloco de exemplo dentro do `roadmap.md`: histórico, sem correção planejada.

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

O comando `trama agent` (Hermes) e o `trama project` (chats) não existem na especificação. O `trama project` saiu do código no PR 23 (19/12), por decisão do dono. O PR 15 foi mesclado na branch do PR 14 depois de ela já ter entrado na `main`.

## Fase · Plugin (T-46 a T-53)

Decisão de 18/12: Trama vira um plugin do Claude Code com uma skill de entrada (`using-trama`) que roteia cada pedido para a skill da etapa. O plano está em `_trama_dev/docs/plano-plugin.md`.

| Tarefa                                    | Estado       | Observação                                                                                                                 |
| ----------------------------------------- | ------------ | -------------------------------------------------------------------------------------------------------------------------- |
| T-46 Esqueleto do plugin                  | Feito        | PR 29: `.claude-plugin/`, dez skills em `skills/` com nomes em inglês                                                       |
| T-47 Skill de entrada e início de sessão  | Feito        | PR 30 (empilhado no PR 29): `using-trama` e `hooks/session-start`                                                           |
| T-48 Hooks e subagentes no plugin         | Feito        | PR 35: guardas em `hooks/`, subagentes em `agents/`                                                                         |
| T-49 CLI instalável                       | Parcial      | PR 57: `trama --version`. PRs 58 e 59 (abertos juntos no 59): skills chamam o CLI instalado e o `hooks/session-start` confere a versão |
| T-50 Instalação de time                   | Não iniciada |                                                                                                                            |
| T-51 Testes de roteamento                 | Não iniciada | Precisa de `claude -p` para rodar os prompts de `_trama_dev/evals/roteamento/`                                              |
| T-52 Piloto e versão                      | Não iniciada | Precisa da tag de release e de dois devs usando o plugin por uma semana                                                     |
| T-53 Camada de segurança na revisão       | Feito        | PR 51: revisor de segurança obrigatório; `trama review check` recusa relatório sem ele                                      |

Nenhuma tag de release existe ainda. O nome da tag é decisão do dono: o CHANGELOG planeja `trama-agent-v0.1.0` para o plugin, e o roadmap da T-52 diz `v0.2.0`.

## Outros PRs de 19/12 a 23/12

- **PR 23 (19/12):** remove o grupo de comandos `trama project`, por decisão do dono (CHANGELOG, Removed).
- **PR 33 (19/12):** o humano aprova no próprio terminal (RN-503, RN-509).
- **PR 34 (docs):** a revisão de segurança entra na especificação como camada obrigatória (RN-606, RN-607).
- **PR 36:** `trama approvals status` diz o motivo real de uma aprovação inválida.
- **PR 37:** `trama implement status` lê a coluna da tarefa no quadro.
- **PR 38:** `trama board move` permite a única volta, Revisão para Em andamento.
- **PR 39:** remove o `cli.py.bak` versionado e ignora arquivos de backup.
- **PR 40 (docs):** o mapa de comandos passa a bater com o CLI.
- **PR 41:** `trama validate` diz o problema quando o documento não é um mapeamento.
- **PR 42:** o quadro é lido como UTF-8 em qualquer plataforma.
- **PR 43:** `trama approve` nunca sobrescreve uma aprovação anterior (RN-504).
- **PR 44:** spec ou quadro inválidos fazem o CLI falhar com erro claro, sem traceback (RN-706).
- **PR 45:** a aprovação válida mais recente é escolhida pelo instante, não pelo texto (RN-505).
- **PR 46:** os testes deixam de usar `isolated_filesystem`, e um `DeprecationWarning` do click falha o teste.
- **PR 47:** `trama approve` recusa um documento fora do repositório (RN-504, RN-706).
- **PR 48:** o CLI lê o `[params]` de `.trama/config.toml` (spec, seção 13; RN-402).
- **PR 49 (docs):** a capa entra no README.
- **PR 50 (docs):** a T-12 do roadmap segue a RN-503.
- **PR 51 (23/12):** T-53, revisão de segurança como camada obrigatória.
- **PR 52 (23/12):** `trama agent` e as dicas do CLI usam os nomes das skills no plugin.
- **PR 53 (23/12):** teste de ponta a ponta do fluxo principal, da spec ao `trama review check`; as asserções `FINDING` marcam onde o CLI diverge da spec.
- **PR 54 (docs, 23/12):** este arquivo atualizado até 23/12.
- **PR 55 (23/12):** teste que confere se os comandos `trama` citados nas skills, no README e em `docs/commands.md` existem no CLI.
- **PR 57 (24/12):** `trama --version` (T-49, RN-912).
- **PR 58 (24/12):** as skills chamam o CLI instalado. Foi mesclado na branch do PR 57 depois que ela já tinha entrado na `main`, então a mudança chega à `main` pelo PR 59.

## Pendências e decisões abertas

1. **Aprovação de teste** `.trama/approvals/plan-doc-2026-12-15.json`: só o dono apaga (RN-509). Ver Próximos passos.
2. **T-04:** reaproveitar `800dad9` (pre-commit e `.importlinter`) ou fechar a tarefa com o `Makefile` atual.
3. **RN-904, o que o scaffold guarda:** `README.md`, `CHANGELOG.md` e `Makefile` ficam na raiz, que todo scaffold copia; a RN-904 não diz o que o `trama-init` faz com eles.
4. **Teste manual da T-03**, numa máquina local.
5. **RN-509 depende da RN-507.** `TRAMA_AGENT` é uma camada que um agente comum respeita: um agente pode apagar a variável ou escrever um JSON de aprovação à mão, e `verify-approvals` só confere hash e autor bot. A garantia vem da RN-507 (`event_id` e workflow de rótulo), que não existe ainda. O hook `secrets_guard` também não bloqueia escrita em `.trama/approvals/` pelo Bash (RN-703).

Decididas pelo dono em 18/12:

- **`trama agent` fica congelado:** nenhuma mudança além das travas da RN-509 até entrar na especificação como tarefa própria.
- **`trama project` sai do código.** Feito no PR 23.
- **Correções em PRs independentes, saindo da `main`**, um assunto por PR, sem empilhar. Exceção aceita: o PR 30 (T-47) ficou empilhado no PR 29 (T-46), porque depende dele.

## Próximos passos

Decisões do dono:

1. Criar a primeira tag de release. O nome é decisão do dono (ver a seção do plugin). Os projetos que adotaram a Trama esperam essa tag para aprovar a spec.
2. Apagar a aprovação de teste em `.trama/approvals/` (só um humano pode, RN-509).
3. Responder a Q 9.5, stack do piloto de produto novo (proposta: Python com FastAPI e PostgreSQL). Bloqueia a T-27.
4. Decidir as divergências de código e especificação: contrato `Approval` (alinhar o código ou mudar a spec antes, regra 10 do `_trama_dev/CLAUDE.md`) e Click ou Typer.

Autônomos, sem o dono:

1. T-49: terminar depois do PR 59 (`uv tool install` e o resto do critério da tarefa).
2. Resolver as divergências que as asserções `FINDING` do teste de ponta a ponta (PR 53) registram: spec como pasta, portão 1 no `plan new`, hash da spec no plano, cartões do plano, requisitos das colunas do quadro.
3. Depois, as tarefas T-24, T-25 e T-27 do roadmap.

## Requisitos da máquina local

- `uv` e Python 3.12.
- `gitleaks` no PATH (o `make check` falha sem ele). Exemplo com Go: `go install github.com/zricethezav/gitleaks/v8@v8.30.1`.
- Sandbox do Claude Code: no Linux e no WSL2, `bubblewrap` e `socat`. Com `failIfUnavailable: true`, o Claude Code se recusa a abrir o projeto sem eles. No Windows nativo o sandbox não roda.
