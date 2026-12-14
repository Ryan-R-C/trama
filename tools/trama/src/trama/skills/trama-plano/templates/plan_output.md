# Formato de Saída do Skill `trama-plano`

## Estrutura do Arquivo Gerado: `docs/plans/NNN-slug.md`

```markdown
# Plano de Implementação: <Título do Plano>

- **Spec SHA-256:** `<hash-256-do-spec-origem>`
- **Risco Identificado:** <risco ou vazio>
- **Checklist de Conclusão:**
  - [ ] Todas as tarefas têm testes unitários aprovados
  - [ ] `make check` passa 100%
  - [ ] Documentação atualizada (`README`, `CHANGELOG`)
  - [ ] PR criado e revisado

## Tarefas

| ID | Título | Camada | Arquivos | Aceite | Testes |
|---|---|---|---|---|---|
| T-001-1 | Descrição da tarefa | model | app/models/*.py | Critério 1 | test_rn01_* |
| T-001-2 | Descrição da tarefa | repository | repo/*.py | Critério 2 | test_rn02_* |
| T-001-3 | Descrição da tarefa | service | services/*.py | Critério 3 | test_rn03_* |

### Riscos Identificados
1. <risco 1>
2. <risco 2>
3. <risco 3>
