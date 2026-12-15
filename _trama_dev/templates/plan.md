# Template de Plano

## Plano de Implementação (T-XXX)

### Contexto
- **Spec SHA-256:** hash do spec aprovado
- **Risco Identificado:** 
- **Dependências:** 

### Tarefas

| ID | Título | Camada | Arquivos | Aceite | Testes |
|---|---|---|---|---|---|
| T-001-1 | Descrição da tarefa | model | app/models/*.py | Critério 1 | test_rn01_* |
| T-001-2 | Descrição da tarefa | repository | repo/*.py | Critério 2 | test_rn02_* |
| T-001-3 | Descrição da tarefa | service | services/*.py | Critério 3 | test_rn03_* |

### Riscos Identificados
1. 
2. 
3. 

### Checklist de Conclusão
- [ ] Todas as tarefas têm testes unitários aprovados
- [ ] `make check` passa 100%
- [ ] Documentação atualizada (`README`, `CHANGELOG`)
- [ ] PR criado e revisado

---

## Instruções de Uso

1. Cada tarefa deve ter **no máximo uma camada** (model | repository | service | controller | view).
2. `arquivos` aceita globs (ex: `app/models/*.py`, `migrations/*_column*.py`).
3. `aceite` lista critérios de aceite explícitos.
4. `testes` lista nomes dos testes unitários que validam a tarefa.
5. Salvar como `docs/plans/NNN-slug.md`.
6. O campo `spec_sha256` deve ser o hash do spec aprovado (SHA-256 normalizado, LF, sem espaços).
7. Inserir no `Plan` Pydantic via `tarefas: List[Task]`.
