# Progresso da execução

Memória entre sessões (RN-201; fluxo em `_trama_dev/CLAUDE.md`, "Session workflow"): leia no início e atualize ao fim de cada etapa. Atualizado em 31/12/2026, a partir da `main` em `4e2efbd` (merge do PR 80); os PRs 81 e 82, empilhados, estão abertos.
## Retomar daqui
- Etapa: correções vindas da análise dos seis projetos que adotaram a Trama no próprio repositório (plano no doc "Plano de melhorias do Trama", 02/01). Pilha: 83, depois os PRs `fix/check-shell-and-tmp`, `feat/in-place-adoption`, `feat/spec-index`, `feat/doctor`, `fix/secrets-file`.
- Ordem de merge: 83 e depois cada PR da pilha acima, na ordem; logo após cada merge, a base do seguinte passa para a `main`. A primeira tag só depois da pilha (decisão 1).
- Próximo passo: o dono responde às decisões abaixo. Sem elas, procurar no roadmap outro item que não dependa dele; a T-24 e a T-25 esperam as decisões 6 e 7, e a T-27 espera a Q 9.5.
## Estado da `main`
CI verde, versão 0.1.11 (0.1.12 ou mais na pilha aberta). A `main` exige PR e o check `check` (`make check`). Nenhuma tag de release existe ainda.
## Fase 0 · Fundação
| Tarefa | Estado | Observação |
| --- | --- | --- |
| T-01 Esqueleto | Feito | PR 1 |
| T-02 Regras para agentes | Feito | PR 2 |
| T-03 Permissões e sandbox | Parcial | PR 3; teste manual nunca registrado |
| T-04 Checagens locais | Parcial | `800dad9` nunca mesclado; ver Pendências |
| T-05 CI e proteção da main | Feito | PR 31 |
## Fase 1 · Núcleo
| Tarefa | Estado | Observação |
| --- | --- | --- |
| T-06 a T-19 | Parcial | PRs 4 e 5; abertas: contrato `Approval`, aprovação de teste, Click/Typer, `segredos.txt`, sem `core/`. Detalhe em `implementation_status.md`. Casos da T-19 cobertos; `trama hooks test` espera a decisão 15 |
## Fase 2 em diante
Até 24/12, nenhuma tarefa a partir da T-20 tinha sido feita como o roadmap descreve; "Não conferida" quer dizer que ninguém conferiu o critério "Pronto quando", mesmo que partes existam.
| Tarefa | Estado | Observação (rótulos de PR que não batem com o roadmap: `implementation_status.md`) |
| --- | --- | --- |
| T-20 Templates de camadas | Não conferida | |
| T-21 Skill de início e `trama init` | Não conferida | `trama init` existe (PRs 60 e 61) |
| T-22 Skill `implement` | Não conferida | A skill existe em `skills/` |
| T-23 Skill `review` | Não conferida | A skill existe em `skills/` |
| T-24 Skill `guided-test` | Não iniciada | Decisão 6 |
| T-25 Skill `publish` | Não iniciada | Decisão 7 |
| T-26 Skill `explain` | Feito | PR 63; não testada com modelo |
| T-27 Piloto Quadro Vivo | Não iniciada | Espera a Q 9.5 |
| T-28 Repositório base como template | Não conferida | |
| T-29 Pastas por ferramenta e `trama sync` | Não conferida | |
| T-30 Skill e comando de adoção | Não conferida | |
| T-31 Guardas portáteis e `trama doctor` | Parcial | PRs 66, 73 e 75; decisões 12 e 13 |
| T-32 a T-45 | Não conferida | |
## Fase · Plugin (`_trama_dev/docs/plano-plugin.md`)
| Tarefa | Estado | Observação |
| --- | --- | --- |
| T-46 Esqueleto do plugin | Feito | PR 29 |
| T-47 Skill de entrada e início de sessão | Feito | PR 30 |
| T-48 Hooks e subagentes no plugin | Feito | PR 35 |
| T-49 CLI instalável | Feito | PRs 57 a 59; a etapa que exige spec aprovada não rodou |
| T-50 Instalação de time | Feito | PRs 60 a 62; falta o teste à mão (decisão 5) |
| T-51 Testes de roteamento | Não iniciada | Precisa de `claude -p` |
| T-52 Piloto e versão | Não iniciada | Precisa da tag e de dois devs por uma semana |
| T-53 Segurança na revisão | Feito | PR 51 |
## Pendências e decisões abertas
- **T-04:** reaproveitar `800dad9` (pre-commit e `.importlinter`) ou fechar a tarefa com o `Makefile` atual?
- **RN-904:** o que o `trama-init` faz com `README.md`, `CHANGELOG.md` e `Makefile` da raiz, que a regra não cita?
- **T-03:** falta o teste manual numa máquina local (push pede confirmação, `.env` negado, `/sandbox` ativo).
- **RN-509 depende da RN-507** (inexistente): um agente ainda pode apagar `TRAMA_AGENT` ou escrever a aprovação à mão, inclusive pelo Bash (RN-703).
- **`trama agent` congelado** (dono, 18/12): só as travas da RN-509 até virar tarefa na especificação.
## Próximos passos
Decisões do dono:

1. Criar a primeira tag de release: qual nome (`trama-agent-v0.1.0` no CHANGELOG, `v0.2.0` na T-52)? Quem adotou a Trama a espera para aprovar a spec.
2. Apagar a aprovação de teste `.trama/approvals/plan-doc-2026-12-15.json` (só um humano pode, RN-509; RN-904).
3. Responder à Q 9.5, stack do piloto de produto novo (proposta: Python com FastAPI e PostgreSQL); bloqueia a T-27.
4. Alinhar código ou spec: contrato `Approval`, Click ou Typer, e os `FINDING` do PR 53 (spec como pasta, portão 1 no `plan new`, hash da spec no plano, cartões do plano, requisitos das colunas)?
5. Conferir a T-50 à mão: clonar um scaffold, abrir o `claude` na raiz, confiar na pasta e ver a oferta do plugin.
6. T-24: acrescentar `Card.kind` (`TASK | DEBT | GUIDED_TEST_FAILURE`, já na seção 4 da spec, mas não no código) e `trama board add --kind` (RN-608)? Alinha o código à spec.
7. T-25: quem faz commit e push dos arquivos do scaffold antes do PR no app, e como o link do PR chega ao cartão?
8. Estender o guarda de segredos a `Grep` e `Glob`, mudando a RN-703 (`hooks/hooks.json`)? Até lá valem as regras `deny` do `.claude/settings.json`.
9. Arquivo de objetivos: `docs/spec/01-goals.md` (RN-205) ou `01-objectives.md` (skills `interview`, `rules`, `orchestrate` e `docs/commands.md`)?
10. Apertar `hooks/scope_guard.py` (aceita `*/<glob>`, contra a RN-406; libera todas as tarefas quando a aprovação não tem a da branch, contra a RN-510), mudando o que o agente edita? O hook também aceita `TRAMA_TEST_BRANCH` fora dos testes, e a variável troca a branch real: tirar?
11. Forma dos caminhos no plano: relativos a `app/` (RN-406) ou `app/...`? O `trama scope check` aceita as duas (libera dois caminhos em app com pasta `app/`), e `*` atravessa `/`.
12. O que o `trama doctor` (T-31) deve conferir? Primeira lista na RN-813 (PR `feat/doctor`), marcada DEFAULT.
13. Resto da T-31 (`--base` já existe): CI das RN-708/RN-709 (falta checkout da `main` do scaffold e aprovações, T-25), spec no pre-commit (PR 53) e a checagem estrita, que recusa `README.md` e `pyproject.toml` que o hook libera (decisão 10)?
14. `trama verify-approvals` (RN-507 a e b): lê o último autor, não o criador, libera se o git falha ou não há commit, e ignora `event_id`; a RN-706 só cobre guardas. Mudar a spec?
15. `trama hooks test` (T-19): o comando precisa gravar uma aprovação de teste numa pasta temporária para checar o guarda de escopo; a RN-509 não abre exceção. Permitir (só em pasta temporária, sem campos de aprovação humana) ou tirar o comando da T-19?
## Histórico
Histórico de PRs: `implementation_status.md`. Últimos: 76 (hash da RN-203), 77 (CLI recusa pasta), 78 e 79 (este resumo), 80 (hook de fim segue a RN-705), 81 (testes dos hooks cobrem os casos da T-19) e 82 (fluxo de sessão no `_trama_dev/CLAUDE.md`; aberto).

Máquina local: `uv`, Python 3.12, `gitleaks` no PATH; no Linux/WSL2, `bubblewrap` e `socat`.
