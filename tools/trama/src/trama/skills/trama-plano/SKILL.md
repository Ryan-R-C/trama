# Skill: Trama-Plano

## Trigger
> Use quando precisar gerar um `Plan` a partir de um `Spec` aprovado. O skill `trama-plano` lê um arquivo de especificação validado e produz um plano de implementação estruturado, pronto para ser revisado e executado.

## Comportamento
O skill `trama-plano` recebe um spec aprovado e produz:
1. **Lista de Tarefas** — mapeando cada regra de negócio (`RegraNegocio`) para uma tarefa `Task` no plano.
2. **Atribuição de Camada** — sugerir a camada apropriada (model | repository | service | controller | view) para cada tarefa, baseada no tipo de regra.
3. **Critérios de Aceite** — gerar `aceite` descritivo a partir da regra (ex: "limite aceita nulo ou de 1 a 50").
4. **Nomes de Testes** — sugerir nomes de testes unitários padronizados (`test_rnXXX_descricao`).
5. **Arquivos Permitidos** — listar globs de arquivos que cada tarefa pode tocar (baseado no modelo existente).
6. **Riscos Identificados** — extrair riscos do spec (ex: "migração em tabela grande").

O skill deve:
- Ler o spec em `docs/spec/NNN-breve-nome.md` (formato T-07/T-06).
- Validar o spec com `trama validate spec <arquivo>` antes de processar.
- Para cada `RegraNegocio` no spec, criar uma `Task` com:
  - `id`: sequencial (T-001-1, T-001-2, ...)
  - `titulo`: resumo da regra
  - `camada`: sugerida baseado no tipo da regra
  - `arquivos`: globs baseados em convenção (`app/models/*.py`, `migrations/*_*.py`, etc.)
  - `aceite`: derivado da descrição da regra
  - `testes`: nome padronizado `test_rn<XXX>_<descricao>`
- Salvar o plano em `docs/plans/NNN-slug.md`.
- Gerar relatório no console com resumo: total de tarefas, camadas distribuídas, gaps detectados.

## Entrada Esperada
- Caminho para spec aprovado (`--spec` ou `--spec-path`).
- Nome do plano (`--name` ou `--plan-name`, usado no título do documento).
- Diretório de saída para o plano (`--dest` ou `--dest-dir`, padrão: `docs/plans/`).
- Opcional: lista de camadas permitidas (padrão: model|repository|service|controller|view).
- Opcional: sobrescrever plano existente (`--force`).

## Saída Esperada
- Arquivo `docs/plans/NNN-slug.md` no formato template `plan.md` (T-07), contendo:
  - ID e título do plano
  - SHA-256 do spec origem
  - Lista de tarefas geradas
  - Riscos identificados
  - Checklist de conclusão
- Relatório no console:
  ```
  === Plano Gerado a partir do Spec ===
  Spec: docs/spec/001-sistema.md (SHA: abcdef...)
  Tarefas geradas: 5
  - T-001-1: Modelo e migração [model] - 1 arquivo
  - T-001-2: Repository setup [repository] - 2 arquivos
  - T-001-3: Service layer [service] - 1 arquivo
  - T-001-4: Controller endpoints [controller] - 2 arquivos
  - T-001-5: View setup [view] - 1 arquivo
  Riscos: migração em tabela grande; rodar fora do horário de pico
  ▶ Próximos passos: $ uv run --project tools/trama make check
  ```

## Exemplo de Uso

```bash
# Gerar plano a partir de spec aprovada
trama plano --spec docs/spec/001-sistema.md --name "Sistema de Quadros"

# Saída esperada no console:
# === Plano Gerado a partir do Spec ===
# Spec: docs/spec/001-sistema.md (SHA: abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890)
# Tarefas geradas: 5
# - T-001-1: Modelo e migração [model] - arquivos: app/models/column.py, migrations/*_column*.py
# - T-001-2: Repository setup [repository] - arquivos: repo/column_repository.py
# - T-001-3: Service layer [service] - arquivos: services/column_service.py
# - T-001-4: Controller endpoints [controller] - arquivos: app/api/v1/columns.py
# - T-001-5: View setup [view] - arquivos: app/templates/columns.html
# Riscos: migração em tabela grande; rodar fora do horário de pico
# ▶ Arquivo salvo: docs/plans/001-sistema.md
# ▶ Próximos passos: $ uv run --project tools/trama make check
```

## Dependências
- `tools/trama/src/trama/contracts/spec.py` (modelos `Spec` + `RegraNegocio` — T-06).
- `tools/trama/src/trama/contracts/plan.py` (modelo `Plan` + `Task` — T-06).
- Templates de planilha `plan.md` (T-07).
- Expressão regular para identificar `RN-XXX` no spec e mapear para camada/arquivos.

## Mapeamento de Regra → Camada | Arquivos | Aceite | Teste

| Tipo de Regra | Camada Sugerida | Exemplos de Arquivos | Aceite Padrão | Teste Padrão |
|---|---|---|---|---|
| Limite/Validação de valor | model | `app/models/column.py`, `migrations/*_column*.py` | "limite aceita nulo ou de 1 a 50" | `test_rn01_limite_entre_1_e_50` |
| CRUD de recurso | repository | `repo/*_resource.py`, `migrations/*_resource*.py` | "criar, ler, atualizar, deletar recurso" | `test_rn02_crud_recurso` |
| Regra de negócio complexa | service | `services/*_service.py`, `tests/*_service*.py` | "regra X implica restrição Y" | `test_rn03_regra_complexa` |
| Endpoint API | controller | `app/api/v1/*_endpoint.py`, `tests/*_endpoint*.py` | "endpoint responde 200 com dados válidos" | `test_rn04_endpoint_valid` |
| Interface do usuário | view | `app/templates/*`, `app/static/*` | "tela mostra dados corretamente" | `test_rn05_view_correta` |

## Notas
- No ambiente Windows nativo, execução via `uv run --project tools/trama` (sandbox desabilitado).
- O skill deve ser executado a partir da raiz do repositório `trama`.
- O spec de entrada **deve** passar pela validação `trama validate spec` antes de gerar o plano.
- Tarefas com `camada: view` são opcionais e só são geradas se o spec incluir requisitos de interface.
- O campo `spec_sha256` no Plan gerado deve ser copiado do spec de entrada (hash normalizado, LF, sem espaços).

## Próximos Passos (T-12 em diante)
- Implementar skill `trama-aprovar` (T-12) para fluxo de aprovação + verificação de RN.
- Implementar skill `trama-quadro` (T-13) para máquina de estados do quadro Kanban.
- Integrar todos os skills em um workflow `trama init` que siga do briefing ao esqueleto pronto.
