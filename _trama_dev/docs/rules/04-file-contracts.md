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
