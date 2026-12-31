# Progresso da execução

Estado do plano de execução (`_trama_dev/docs/roadmap.md`) por fase. Este arquivo é a memória entre sessões e máquinas (RN-201): leia-o antes de começar uma tarefa e atualize-o no fim de cada uma.

Atualizado em 25/12/2026, a partir da `main` em `bd98a0c` (merge do PR 63) e do GitHub; a revisão contra `regras-de-negocio.md` e `_trama_dev/CLAUDE.md` é a de 23/12.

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

Até 24/12, nenhuma tarefa do roadmap a partir da T-20 tinha sido feita como descrita: os PRs com esses números entregaram outra coisa. A T-26 (PR 63) é a primeira feita como o roadmap descreve.

| PR        | Rotulado como                                       | No roadmap essa tarefa é                                                                                   |
| --------- | --------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| 8, 11     | T-21, T-22, T-23: `task`, `implement`, `review`     | T-22 e T-23 se aproximam (skills `trama-implementar` e `trama-revisar`); não verificadas contra o critério |
| 7, 12, 18 | T-24: comando `trama agent` para agentes Hermes     | T-24 é a skill `trama-teste-guiado`                                                                        |
| 9         | T-25: projetos para agrupar chats                   | T-25 é a skill `trama-publicar`                                                                            |
| 63    | T-26: skill `explain`                               | É a T-26 do roadmap (skill `trama-explicar`, no plugin `explain`), feita como descrita; não testada com modelo |
| 66        | T-31: `trama scope check --staged`                  | É parte da T-31 (guardas portáteis, RN-708). Os templates de pre-commit do scaffold e do app vêm neste PR. Faltam o `trama doctor` (nenhuma RN diz o que ele confere) e as checagens no CI |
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
| T-49 CLI instalável                       | Feito        | PRs 57, 58 e 59. Conferido com `uv tool install` num projeto sem `tools/trama/`; a etapa que exige spec aprovada não rodou. A RN-701 isenta o `session-start` do limite de tempo (decisão do dono, 24/12) |
| T-50 Instalação de time                   | Feito        | PRs 60, 61 e 62. `trama init` e o template declaram o plugin. Falta o teste à mão: clonar, confiar na pasta e ver a oferta do plugin |
| T-51 Testes de roteamento                 | Não iniciada | Precisa de `claude -p` para rodar os prompts de `_trama_dev/evals/roteamento/`                                              |
| T-52 Piloto e versão                      | Não iniciada | Precisa da tag de release e de dois devs usando o plugin por uma semana                                                     |
| T-53 Camada de segurança na revisão       | Feito        | PR 51: revisor de segurança obrigatório; `trama review check` recusa relatório sem ele                                      |

Nenhuma tag de release existe ainda. O nome da tag é decisão do dono: o CHANGELOG planeja `trama-agent-v0.1.0` para o plugin, e o roadmap da T-52 diz `v0.2.0`.

## Outros PRs de 19/12 a 25/12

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
- **PR 59 (24/12):** o `hooks/session-start` confere a versão do CLI instalado (T-49, RN-912) e a RN-701 ganha a exceção do `session-start`. Trouxe para a `main` a mudança do PR 58.
- **PRs 60 e 61 (24/12):** `trama init` e o template declaram o plugin (T-50, RN-909). Foram mesclados nas branches de base antigas; o PR 62, aberto pelo dono, levou os dois para a `main`.
- **PR 63 (25/12):** skill `explain`, que responde citando RN, ADR e `arquivo:linha`, só com ferramentas de leitura (T-26). Plugin 0.1.7.
- **PR 64 (docs, 25/12):** este arquivo atualizado até 25/12. Os PRs 64 e 65 foram mesclados nas branches de base antigas; chegam à `main` pelo PR 66.
- **PR 65 (25/12):** o hook de escopo escolhe a aprovação mais recente pelo instante entre as que têm o hash do plano, e bloqueia quando o plano aprovado sumiu (RN-505). Plugin 0.1.8.
- **PR 66 (25/12):** `trama scope check --staged` (parte da T-31, RN-708).
- **PR 67 (25/12):** o hook de escopo lê a tarefa na branch do app, não na do scaffold (RN-702). Antes, num scaffold real, ele bloqueava toda edição em `app/`. Plugin 0.1.9.
- **PR 68 (25/12):** `trama approvals status` ordena as aprovações pelo instante (RN-505).
- **PR 70 (30/12):** leva para a `main` os PRs 67, 68 e 69, que foram mesclados nas branches de base antigas.
- **PR 73 (30/12):** templates de pre-commit do scaffold e do app (parte da T-31, RN-708 e RN-202); o `trama validate` aceita vários arquivos.
- **PR 75 (30/12):** `trama scope check --base <ref>`, modo de intervalo para o CI (parte da T-31, RN-708).
- **PR 76 (30/12):** o hash das aprovações segue a RN-203 (uma só quebra de linha no fim; só CRLF e CR viram LF), igual no CLI e no hook de escopo, com teste de paridade. Aprovações gravadas antes podem deixar de valer (a maioria deixa). O hook bloqueia plano que não é UTF-8. Plugin 0.1.10.
- **PR <próximo> (31/12):** os argumentos de arquivo do CLI recusam pasta com erro de uso, sem traceback.

## Pendências e decisões abertas

1. **Aprovação de teste** `.trama/approvals/plan-doc-2026-12-15.json`: só o dono apaga (RN-509). Ver Próximos passos.
2. **T-04:** reaproveitar `800dad9` (pre-commit e `.importlinter`) ou fechar a tarefa com o `Makefile` atual.
3. **RN-904, o que o scaffold guarda:** `README.md`, `CHANGELOG.md` e `Makefile` ficam na raiz, que todo scaffold copia; a RN-904 não diz o que o `trama-init` faz com eles.
4. **Teste manual da T-03**, numa máquina local.
5. **RN-509 depende da RN-507.** `TRAMA_AGENT` é uma camada que um agente comum respeita: um agente pode apagar a variável ou escrever um JSON de aprovação à mão, e `verify-approvals` só confere hash e autor bot. A garantia vem da RN-507 (`event_id` e workflow de rótulo), que não existe ainda. O hook `secrets_guard` também não bloqueia escrita em `.trama/approvals/` pelo Bash (RN-703).

Decididas pelo dono em 18/12:

- **`trama agent` fica congelado:** nenhuma mudança além das travas da RN-509 até entrar na especificação como tarefa própria.
- **`trama project` sai do código.** Feito no PR 23.
- **Correções em PRs independentes, saindo da `main`**, um assunto por PR, sem empilhar. Exceção aceita: o PR 30 (T-47) ficou empilhado no PR 29 (T-46), porque depende dele. Trocada em 24/12: os PRs das rotinas agora são empilhados, e cada um diz a ordem de merge. Ao mesclar uma pilha, mescle um PR por vez e espere a base do seguinte virar a `main`; os PRs 58, 60, 61, 64, 65, 67, 68 e 69 caíram em branches antigas por isso.

## Próximos passos

Decisões do dono:

1. Criar a primeira tag de release. O nome é decisão do dono (ver a seção do plugin). Os projetos que adotaram a Trama esperam essa tag para aprovar a spec.
2. Apagar a aprovação de teste em `.trama/approvals/` (só um humano pode, RN-509).
3. Responder a Q 9.5, stack do piloto de produto novo (proposta: Python com FastAPI e PostgreSQL). Bloqueia a T-27.
4. Decidir as divergências de código e especificação: contrato `Approval` (alinhar o código ou mudar a spec antes, regra 10 do `_trama_dev/CLAUDE.md`), Click ou Typer, e as que as asserções `FINDING` do teste de ponta a ponta (PR 53) registram: spec como pasta, portão 1 no `plan new`, hash da spec no plano, cartões do plano, requisitos das colunas do quadro.
5. Conferir a T-50 à mão: clonar um scaffold, abrir o `claude` na raiz, confiar na pasta e ver a oferta do plugin.
6. T-24 (`guided-test`): a RN-608 pede o cartão `GUIDED_TEST_FAILURE`, mas o quadro não tem tipo de cartão (`Card.kind`, seção 4 da spec) e o `trama board add` não aceita `--kind`. Acrescentar o campo é divergência de código e spec.
7. T-25 (`publish`): dizer quem faz commit e push dos arquivos do scaffold antes do PR no app (sem isso os links do PR podem não abrir) e como o link do PR chega ao cartão.
8. RN-703 cobre só `Read`, `Edit`, `Write` e `Bash`, e o `matcher` do guarda de segredos em `hooks/hooks.json` segue a regra. `Grep` e `Glob` também leem arquivos: estender o guarda a eles muda a RN-703. Até lá, a proteção nessas ferramentas são as regras `deny` do `.claude/settings.json`.
9. Nome do arquivo de objetivos: a RN-205 diz `docs/spec/01-goals.md`, mas as skills `interview`, `rules` e `orchestrate` e o `docs/commands.md` usam `01-objectives.md`.
10. Escopo no hook `hooks/scope_guard.py`, mais frouxo que a spec: aceita caminhos com sufixo igual (`*/<glob>`), contra a RN-406 ("exatamente os caminhos"), e libera os arquivos de todas as tarefas quando a aprovação não tem a da branch, contra a RN-510. O `trama scope check` (PR 66) já é estrito; mudar o hook muda o que o agente pode editar.
11. Forma dos caminhos no plano: a RN-406 diz relativos a `app/`, mas os planos escrevem `app/...`. O `trama scope check` aceita as duas formas, e num app com pasta `app/` própria (Rails, Next) isso libera dois caminhos. Também: um `*` no caminho atravessa `/`.
12. `trama doctor` (T-31): dizer o que ele deve conferir.
13. T-31, o que sobra: o modo de intervalo para o CI já existe no CLI (`--base`); a metade de CI da RN-708 e da RN-709 ainda precisa do checkout da `main` do scaffold e das aprovações enviadas ao scaffold (T-25); a spec não é validada no pre-commit (FINDING do PR 53); e a checagem estrita recusa arquivos do app que o hook deixa o agente editar, como `README.md` e `pyproject.toml` (decisão 10).
14. `trama verify-approvals` (RN-507): lê o autor do último commit do arquivo, não do que o criou (RN-507 a), e libera a aprovação quando o git falha ou o arquivo não tem commit. Também não confere o `event_id` (RN-507 a e b). A RN-706 (falha fechada) cobre só os guardas, então mudar isso é decisão de spec.

Autônomos, sem o dono:

1. T-24 e T-25, depois das decisões 6 e 7. A T-27 espera a Q 9.5.

## Requisitos da máquina local

- `uv` e Python 3.12.
- `gitleaks` no PATH (o `make check` falha sem ele). Exemplo com Go: `go install github.com/zricethezav/gitleaks/v8@v8.30.1`.
- Sandbox do Claude Code: no Linux e no WSL2, `bubblewrap` e `socat`. Com `failIfUnavailable: true`, o Claude Code se recusa a abrir o projeto sem eles. No Windows nativo o sandbox não roda.
