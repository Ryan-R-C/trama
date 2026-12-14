# Skill: trama-arquitetura

## Trigger
> Use quando precisar gerar o esqueleto inicial (scaffolding) de uma aplicação FastAPI seguindo a arquitetura Model-View-Controller (MVC) ou layered architecture, com criação de ADRs para decisões de projeto.

## Comportamento
O skill `trama-arquitetura` recebe parâmetros de configuração e produz:
1. **Estrutura de pastas** — layout padrão `src/trama/` ou caminho personalizado.
2. **Models** — modelos Pydantic e SQLAlchemy (ou ORM alternativo) baseados no spec aprovado.
3. **Repositories** — interface e implementação para acesso a dados.
4. **Services** — lógica de negócio isolada, injetando repositories.
5. **Controllers/Routers** — endpoints FastAPI com validação de entrada e saída.
6. **ADRs** — Arquitetura Decision Records para decisões tomadas durante a implementação.
7. **Configuração** — `pyproject.toml` atualizado com dependências, linters e scripts.

O skill deve:
- Ler o spec aprovado (`docs/spec/NNN-breve-nome.md`) e extrair entidades, regras e requisitos.
- Gerar models Pydantic alinhados ao contrato `Spec` e `RegraNegocio` (T-06).
- Gerar routes FastAPI com `trama validate` integrados (validação de query/path params).
- Criar ADRs para decisões arquiteturais notáveis (ex: escolha de ORM, padrão de validação, estrutura de erro).
- Atualizar `pyproject.toml` com novas dependências se necessário.
- Manter consistência com o template `trama-validate` e `make check`.

## Entrada Esperada
- Caminho para spec aprovado (`--spec` ou `--spec-path`).
- Nome do projeto/application (`--name`).
- Diretório de saída (`--dest` ou `--dest-dir`, padrão: `src/trama/`).
- Opcional: lista de ADRs já existentes para não recriar.
- Opcional: escolher ORM (SQLAlchemy, Pydantic-AOI, None).

## Saída Esperada
- Estrutura de pastas criada em `--dest-dir`:
  ```
  src/trama/
  ├── app/
  │   ├── __init__.py
  │   ├── main.py          # FastAPI app entry
  │   ├── config.py        # Configurações gerais
  │   ├── models/          # Models Pydantic + SQLAlchemy models
  │   ├── schemas/         # JSON Schemas (se usado)
  │   ├── repository/      # Repository pattern
  │   ├── service/         # Service layer with business logic
  │   ├── router/          # FastAPI routers (endpoints)
  │   └── errors/          # Custom exceptions handlers
  ├── pyproject.toml       # Atualizado com dependências
  └── adr/                 # ADRs gerados
  ```
- Relatório no console resumindo:
  - Quantos models gerados.
  - Quantos endpoints (routes) criados.
  - Quantos ADRs criados.
  - Dependências adicionadas ao `pyproject.toml`.
  - Comandos para rodar: `uv sync`, `make check`, `uv run tramateste`.

## Exemplo de Uso

```bash
# Gerar esqueleto a partir de spec aprovado
trama arquitetura --spec docs/spec/001-sistema.md --name "MinhaAplicacao" --dest ./src/minha_app

# Saída esperada no console:
# === Esqueleto FastAPI-MVC gerado ===
# ✅ 4 models Pydantic criados (column, card, approval, spec)
# ✅ 3 endpoints definidos (GET /columns, POST /columns, PUT /columns/{id})
# ✅ 2 ADRs criados (escolha de ORM, padrão de erro)
# 📦 Dependências adicionadas: pydantic-sqlalchemy, fastapi-utils
# ▶️ Próximos passos:
#   $ uv sync
#   $ make check
#   $ uv run app.main
```

## Dependências Padrão (adicionadas ao pyproject.toml se necessário)
- `fastapi`, `uvicorn` — servidor web
- `pydantic` — validação de dados (já incluído)
- `sqlalchemy` ou `pydantic-aoi` — ORM (padrão: SQLAlchemy)
- `fastapi-utils` — utilitários úteis
- `pytest`, `ruff`, `mypy` — já fazem parte do projeto

## Notas
- No ambiente Windows nativo, execução via `uv run --project tools/trama` (sandbox desabilitado).
- O skill deve ser executado a partir da raiz do repositório `trama`.
- ADRs são gerados no formato `docs/adr/NNN-titulo.md` (template T-07).
- Caso já existam models/repositories, o skill deve oferecer flag `--overwrite` ou `--merge` para não apagar trabalho existente.

## Próximos Passos (T-11 em diante)
- Implementar skill `trama-plano` (T-11) para geração de planos a partir de specs aprovadas.
- Criar skill `trama-aprovar` (T-12) para fluxo de aprovação + verificação de RN.
- Criar skill `trama-quadro` (T-13) para máquina de estados do quadro Kanban.
- Integrar todos os skills em um workflow automatizado `trama init` que siga do briefing ao esqueleto pronto.
